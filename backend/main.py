"""
VoiceRAG Backend API
FastAPI application with authentication, file processing, and RAG
"""
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, EmailStr, validator
from sqlalchemy.orm import Session
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import uuid
import os
import shutil
from pathlib import Path

# Import local modules
from database import get_db, engine, Base
from models import User, Organization, File as FileModel, Session as SessionModel, Message, Connection
from auth import (
    get_current_user,
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_password_hash,
    require_organization_admin
)
from services.file_processor import file_processor
from services.rag import rag_service
from services.llm import llm_service
from services.tts import tts_service
from services.whisper_stt import whisper_stt_service
from services.db_connector import db_connector

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="VoiceRAG API",
    description="Voice-powered RAG platform with authentication",
    version="2.0"
)

# CORS configuration
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload directory
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
UPLOAD_DIR.mkdir(exist_ok=True)

# Vosk model directory
VOSK_MODEL_DIR = Path("./vosk-model")
VOSK_MODEL_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))
MAX_FILE_SIZE = MAX_FILE_SIZE_MB * 1024 * 1024  # Convert to bytes


# ============================================================================
# Pydantic Models (Request/Response schemas)
# ============================================================================

class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    account_type: str  # 'individual' or 'organization'
    organization_name: Optional[str] = None

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one number')
        return v

    @validator('account_type')
    def validate_account_type(cls, v):
        if v not in ['individual', 'organization']:
            raise ValueError('account_type must be "individual" or "organization"')
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    query: str
    mode: str  # 'file' or 'company'


class ConnectionRequest(BaseModel):
    name: str
    type: str = "postgresql"
    host: str
    port: int
    database: str
    username: str
    password: str


class SyncRequest(BaseModel):
    connection_id: str
    allowed_tables: Dict[str, List[str]]  # {table_name: [columns]}


# ============================================================================
# Health Check
# ============================================================================

@app.get("/")
async def health_check():
    """API health check endpoint"""
    return {
        "status": "online",
        "service": "VoiceRAG API",
        "version": "2.0",
        "timestamp": datetime.utcnow().isoformat()
    }


# ============================================================================
# Vosk Model Serving (for offline voice recognition)
# ============================================================================

@app.get("/api/vosk-model")
async def serve_vosk_model():
    """Serve Vosk model zip file for offline voice recognition"""
    model_path = VOSK_MODEL_DIR / "vosk-model-small-en-us-0.15.zip"

    if not model_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vosk model not found. Please download it first."
        )

    return FileResponse(
        path=str(model_path),
        media_type="application/zip",
        filename="vosk-model-small-en-us-0.15.zip"
    )


# ============================================================================
# Authentication Endpoints
# ============================================================================

@app.post("/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(request: SignupRequest, db: Session = Depends(get_db)):
    """User signup endpoint"""

    # Check if email already exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Hash password
    password_hash = get_password_hash(request.password)

    # Create user based on account type
    if request.account_type == "individual":
        # Individual user
        new_user = User(
            email=request.email,
            password_hash=password_hash,
            name=request.name,
            account_type="individual",
            email_verified=True  # Skip email verification for MVP
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "user": {
                "id": str(new_user.id),
                "email": new_user.email,
                "name": new_user.name,
                "account_type": new_user.account_type,
                "email_verified": new_user.email_verified
            },
            "message": "Individual account created successfully"
        }

    elif request.account_type == "organization":
        if not request.organization_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="organization_name required for organization accounts"
            )

        # Create organization first
        new_org = Organization(
            name=request.organization_name
        )
        db.add(new_org)
        db.flush()  # Get ID without committing

        # Create user as organization owner
        new_user = User(
            email=request.email,
            password_hash=password_hash,
            name=request.name,
            account_type="organization",
            organization_id=new_org.id,
            role="owner",
            email_verified=True  # Skip email verification for MVP
        )
        db.add(new_user)

        # Update organization owner
        new_org.owner_id = new_user.id

        db.commit()
        db.refresh(new_user)
        db.refresh(new_org)

        return {
            "user": {
                "id": str(new_user.id),
                "email": new_user.email,
                "name": new_user.name,
                "account_type": new_user.account_type,
                "role": new_user.role,
                "organization": {
                    "id": str(new_org.id),
                    "name": new_org.name
                }
            },
            "message": "Organization account created successfully"
        }


@app.post("/auth/login")
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """User login endpoint"""
    try:
        # Authenticate user
        user = authenticate_user(db, request.email, request.password)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        # Create tokens
        access_token = create_access_token(data={"sub": str(user.id)})
        refresh_token = create_refresh_token(data={"sub": str(user.id)})

        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "name": user.name,
                "account_type": user.account_type,
                "organization_id": str(user.organization_id) if user.organization_id else None,
                "role": user.role,
                "email_verified": user.email_verified
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"[LOGIN ERROR] {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login error: {str(e)}"
        )


@app.get("/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "name": current_user.name,
        "account_type": current_user.account_type,
        "organization_id": str(current_user.organization_id) if current_user.organization_id else None,
        "role": current_user.role,
        "email_verified": current_user.email_verified,
        "created_at": current_user.created_at.isoformat()
    }


# ============================================================================
# File Upload Endpoint
# ============================================================================

@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and process file (PDF, DOCX, PPTX)"""

    # Validate file type
    allowed_extensions = {'.pdf', '.docx', '.pptx'}
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Read file content to check size
    file_content = await file.read()
    file_size = len(file_content)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE_MB}MB"
        )

    try:
        # Generate unique filename
        file_id = str(uuid.uuid4())
        filename = f"{file_id}{file_ext}"
        file_path = UPLOAD_DIR / filename

        # Save file
        with open(file_path, 'wb') as f:
            f.write(file_content)

        # Extract text and create chunks
        file_type = file_ext[1:]  # Remove dot
        full_text, chunks = file_processor.process_file(str(file_path), file_type)

        # Calculate expiry time
        expiry_time = datetime.utcnow() + timedelta(days=30)

        # Create file record in database
        file_record = FileModel(
            id=uuid.UUID(file_id),
            user_id=current_user.id,
            organization_id=current_user.organization_id,
            filename=filename,
            original_filename=file.filename,
            file_type=file_type,
            file_size=file_size,
            file_path=str(file_path),
            chunks_count=len(chunks),
            status="processing",
            expires_at=expiry_time
        )
        db.add(file_record)
        db.commit()

        # Generate embeddings and store in vector DB
        metadatas = []
        ids = []

        for i, chunk in enumerate(chunks):
            metadata = {
                "user_id": str(current_user.id),
                "file_id": file_id,
                "account_type": current_user.account_type,
                "chunk_index": i,
                "source": file.filename
            }

            if current_user.organization_id:
                metadata["organization_id"] = str(current_user.organization_id)

            metadatas.append(metadata)
            ids.append(f"{file_id}_chunk_{i}")

        # Add to vector database
        rag_service.add_documents(
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )

        # Update file status
        file_record.status = "ready"
        db.commit()

        return {
            "file_id": file_id,
            "filename": file.filename,
            "file_type": file_type,
            "chunks_created": len(chunks),
            "status": "ready",
            "message": "File uploaded and processed successfully"
        }

    except Exception as e:
        # Clean up on error
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing file: {str(e)}"
        )


# ============================================================================
# Chat Endpoint
# ============================================================================

@app.get("/api/files")
async def list_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all uploaded files for current user"""
    try:
        if current_user.account_type == "individual":
            files = db.query(FileModel).filter(
                FileModel.user_id == current_user.id
            ).order_by(FileModel.created_at.desc()).all()
        else:
            files = db.query(FileModel).filter(
                FileModel.organization_id == current_user.organization_id
            ).order_by(FileModel.created_at.desc()).all()

        return {
            "files": [
                {
                    "id": str(f.id),
                    "filename": f.original_filename,
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "status": f.status,
                    "created_at": f.created_at.isoformat()
                }
                for f in files
            ]
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing files: {str(e)}"
        )


@app.delete("/api/files/{file_id}")
async def delete_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an uploaded file and its embeddings"""
    try:
        # Get file record
        file_record = db.query(FileModel).filter(FileModel.id == uuid.UUID(file_id)).first()

        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )

        # Check ownership
        if current_user.account_type == "individual":
            if file_record.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to delete this file"
                )
        else:
            if file_record.organization_id != current_user.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to delete this file"
                )

        # Delete embeddings from vector database
        rag_service.delete_by_filter({"file_id": str(file_id)})

        # Delete physical file
        file_path = UPLOAD_DIR / file_record.filename
        if file_path.exists():
            file_path.unlink()

        # Delete database record
        db.delete(file_record)
        db.commit()

        return {
            "message": "File deleted successfully",
            "file_id": file_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting file: {str(e)}"
        )


@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Chat with uploaded files or company data (or general chat if no file)"""

    try:
        context = ""
        query_results = None

        # Step 1: Refine voice query using LLM (cleans up garbled input)
        print(f"[CHAT] Original query: {request.query}")
        refined_query = await llm_service.refine_query(request.query)
        print(f"[CHAT] Refined query: {refined_query}")

        # Build base filter for vector search based on account type
        if current_user.account_type == "individual":
            base_filter = {
                "$and": [
                    {"user_id": {"$eq": str(current_user.id)}},
                    {"account_type": {"$eq": "individual"}}
                ]
            }
        else:
            base_filter = {
                "$and": [
                    {"organization_id": {"$eq": str(current_user.organization_id)}},
                    {"account_type": {"$eq": "organization"}}
                ]
            }

        # If session_id (file_id) is provided, add file filter
        if request.session_id:
            print(f"[RAG] Searching SPECIFIC file: {request.session_id}")
            base_filter["$and"].append({"file_id": {"$eq": request.session_id}})
        else:
            print(f"[RAG] Searching ALL user files (general chat mode)")

        # Step 2: Detect if this is a summary/overview query - retrieve more chunks
        summary_keywords = [
            'summary', 'summarize', 'overview', 'about', 'what is', 'what\'s',
            'explain', 'describe', 'tell me about', 'give me', 'show me',
            'what does', 'what are', 'how does', 'what kind', 'brief',
            'main points', 'key points', 'introduction', 'intro'
        ]
        is_summary_query = any(keyword in refined_query.lower() for keyword in summary_keywords)

        # More aggressive chunk retrieval for better context
        # Summary: 16 chunks, Regular: 8 chunks (doubled from 4)
        n_results = 16 if is_summary_query else 8

        # Step 3: Query vector database using REFINED query
        query_results = rag_service.query(
            query_text=refined_query,  # Use refined query for better search
            filter_dict=base_filter,
            n_results=n_results
        )

        # If we got very few results, try again with relaxed search
        documents = query_results.get('documents', [[]])
        if query_results and documents and len(documents) > 0 and len(documents[0]) < 3:
            print(f"[RAG] First query returned {len(query_results.get('documents', [[]])[0])} results, trying broader search...")
            query_results = rag_service.query(
                query_text=refined_query,  # Use refined query
                filter_dict=base_filter,
                n_results=n_results * 2  # Try double
            )

        # Build context
        documents = query_results.get('documents', [[]])
        if query_results and documents and len(documents) > 0 and len(documents[0]) > 0:
            context = rag_service.build_context(query_results)
            print(f"[RAG] Retrieved {len(documents[0])} chunks from documents")
        else:
            context = "No relevant document context found for this query."
            print(f"[RAG] No documents found matching query")

        # Get conversation history (last 4 messages)
        conversation_history = []
        if request.session_id:
            recent_messages = db.query(Message).filter(
                Message.session_id == uuid.UUID(request.session_id)
            ).order_by(Message.created_at.desc()).limit(4).all()

            for msg in reversed(recent_messages):
                conversation_history.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # Step 4: Generate final response using ORIGINAL query
        # (so AI responds to what user actually said, not the refined version)
        response_text = await llm_service.generate_response(
            query=request.query,  # Use original query for natural response
            context=context,
            conversation_history=conversation_history
        )

        # Extract sources (only if we have query results)
        sources = rag_service.extract_sources(query_results) if query_results else []

        return {
            "response": response_text,
            "sources": sources,
            "session_id": request.session_id
        }

    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"[ERROR] Chat endpoint crashed: {str(e)}")
        print(f"[ERROR] Traceback:\n{error_trace}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating response: {str(e)}"
        )


# ============================================================================
# Text-to-Speech Endpoint
# ============================================================================

class TTSRequest(BaseModel):
    text: str

@app.post("/api/tts")
async def text_to_speech(
    request: TTSRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Convert text to speech using ElevenLabs
    Returns audio/mpeg stream
    """
    try:
        from fastapi.responses import StreamingResponse
        import io

        # Generate speech
        audio_bytes = await tts_service.generate_speech(request.text)

        # Return as streaming audio
        return StreamingResponse(
            io.BytesIO(audio_bytes),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline; filename=speech.mp3"
            }
        )
    except ValueError as e:
        # API key not set - return message for client to use fallback
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    except Exception as e:
        print(f"[TTS] Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"TTS error: {str(e)}"
        )


# ============================================================================
# Speech-to-Text Endpoint (Whisper)
# ============================================================================

@app.post("/api/whisper/transcribe")
async def whisper_transcribe(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Transcribe audio to text using OpenAI Whisper API
    Supports: mp3, mp4, mpeg, mpga, m4a, wav, webm
    """
    try:
        print(f"[Whisper] Received audio file: {audio.filename}, type: {audio.content_type}")

        # Transcribe audio
        text = await whisper_stt_service.transcribe(audio)

        print(f"[Whisper] Transcription: {text}")

        return {"text": text}
    except ValueError as e:
        # API key not set - return error for client to use fallback
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    except Exception as e:
        print(f"[Whisper] Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription error: {str(e)}"
        )


# ============================================================================
# Admin Endpoints (Organization Only)
# ============================================================================

@app.post("/api/admin/connections")
async def create_connection(
    request: ConnectionRequest,
    current_user: User = Depends(require_organization_admin),
    db: Session = Depends(get_db)
):
    """Create database connection (organization admin only)"""

    # Test connection
    success, error = db_connector.test_connection(
        host=request.host,
        port=request.port,
        database=request.database,
        username=request.username,
        password=request.password
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Connection test failed: {error}"
        )

    # Check permissions
    has_perms, allowed_tables, perm_error = db_connector.check_permissions(
        host=request.host,
        port=request.port,
        database=request.database,
        username=request.username,
        password=request.password
    )

    if not has_perms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=perm_error
        )

    # Encrypt password
    encrypted_password = db_connector.encrypt_password(request.password)

    # Create connection record
    connection = Connection(
        organization_id=current_user.organization_id,
        name=request.name,
        type=request.type,
        host=request.host,
        port=request.port,
        database=request.database,
        username=request.username,
        password=encrypted_password,
        status="active",
        health_status="healthy"
    )

    db.add(connection)
    db.commit()
    db.refresh(connection)

    return {
        "connection_id": str(connection.id),
        "name": connection.name,
        "status": "connected",
        "allowed_tables": allowed_tables,
        "message": "Connection created successfully"
    }


@app.get("/api/admin/connections")
async def get_connections(
    current_user: User = Depends(require_organization_admin),
    db: Session = Depends(get_db)
):
    """Get all connections for organization"""

    connections = db.query(Connection).filter(
        Connection.organization_id == current_user.organization_id
    ).all()

    return {
        "connections": [
            {
                "id": str(conn.id),
                "name": conn.name,
                "type": conn.type,
                "host": conn.host,
                "database": conn.database,
                "status": conn.status,
                "health_status": conn.health_status,
                "created_at": conn.created_at.isoformat()
            }
            for conn in connections
        ]
    }


@app.get("/api/admin/schema/{connection_id}")
async def get_schema(
    connection_id: str,
    current_user: User = Depends(require_organization_admin),
    db: Session = Depends(get_db)
):
    """Get database schema for connection"""

    # Get connection
    connection = db.query(Connection).filter(
        Connection.id == uuid.UUID(connection_id),
        Connection.organization_id == current_user.organization_id
    ).first()

    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found"
        )

    # Decrypt password
    password = db_connector.decrypt_password(connection.password)

    # Get schema
    schema = db_connector.get_schema(
        host=connection.host,
        port=connection.port,
        database=connection.database,
        username=connection.username,
        password=password
    )

    return {"schema": schema}


# ============================================================================
# Run Application
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True
    )

