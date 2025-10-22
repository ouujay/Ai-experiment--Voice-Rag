# VoiceRAG - Voice-Powered Document Q&A System

A full-stack application that enables voice-based interaction with your documents using RAG (Retrieval-Augmented Generation), offline voice recognition, and natural language processing.

## Features

### Core Capabilities
- **Offline Voice Recognition**: Uses Vosk for privacy-focused, offline speech-to-text
- **Text-to-Speech**: Natural voice responses using Web Speech Synthesis API
- **RAG System**: Hybrid TF-IDF + Word2Vec embeddings for semantic document search
- **Two-Pass LLM**: Cleans up voice transcription errors before processing queries
- **Real-time Transcription**: Live display of what you're saying
- **Smart Interruption**: Stop AI responses mid-sentence with intelligent microphone handling
- **Multi-File Search**: Search across all uploaded documents with source attribution
- **File-Specific Queries**: Target individual documents for focused searches

### User Experience
- Live transcript display while speaking
- Manual "Process Now" button for immediate query processing
- Auto silence detection (2 seconds)
- Glassmorphism UI with smooth animations
- Source citations in responses
- Processing status indicators

### Technical Stack
- **Backend**: FastAPI + PostgreSQL + ChromaDB
- **Frontend**: React + Vite
- **Voice**: Vosk (offline recognition) + Web Speech Synthesis
- **AI**: Together AI API (customizable)
- **Embeddings**: TF-IDF + Word2Vec (trained on your documents)

## Prerequisites

- Python 3.8+
- Node.js 16+
- PostgreSQL database
- Together AI API key (or configure your own LLM provider)

## Installation

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd voice-rag
```

### 2. Backend Setup

#### Install Python Dependencies
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

#### Configure Environment Variables
```bash
# Copy example environment file
cp backend/.env.example backend/.env

# Edit backend/.env with your credentials:
# - TOGETHER_API_KEY: Get from https://api.together.xyz/
# - DATABASE_URL: Your PostgreSQL connection string
# - JWT_SECRET_KEY: Generate with: python -c "import secrets; print(secrets.token_hex(32))"
# - ENCRYPTION_KEY: Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

#### Setup Database
```bash
# Create database
createdb voicerag

# Or using psql:
psql -U postgres -c "CREATE DATABASE voicerag;"

# Initialize tables
cd backend
python init_tables.py
```

#### Download Vosk Model
```bash
# Download the small English model (~39MB)
cd backend
mkdir vosk-model
cd vosk-model
# Download from: https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
# Extract to: backend/vosk-model/vosk-model-small-en-us-0.15/
```

### 3. Frontend Setup

```bash
cd voicerag

# Install dependencies
npm install

# Copy example environment file
cp .env.example .env

# Edit .env if needed (default: http://localhost:8000)
```

## Running the Application

### Start Backend (Terminal 1)
```bash
cd backend
# Windows:
..\venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000

# macOS/Linux:
../venv/bin/python -m uvicorn main:app --reload --port 8000
```

### Start Frontend (Terminal 2)
```bash
cd voicerag
npm run dev
```

### Access the Application
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## Usage

### First-Time Setup
1. Create an account on the signup page
2. Login with your credentials
3. Upload documents (PDF, TXT, DOCX supported)
4. Wait for embedding models to train (automatic on first upload)

### Voice Interaction
1. Click the microphone orb to start a voice session
2. Grant microphone permissions when prompted
3. Speak your question
4. Options:
   - Wait 2 seconds for auto-processing
   - Click "Process Now" for immediate processing
   - Click "Interrupt" to stop AI mid-response

### Features in Action
- **Live Transcript**: Cyan box shows real-time transcription
- **Processing Indicator**: Orange text shows when RAG is working
- **Voice Cleanup**: System automatically fixes voice recognition errors
- **Source Citations**: Responses include which documents were referenced

## Architecture

### Embedding System
- **TF-IDF**: Identifies important terms in documents
- **Word2Vec**: Creates semantic word vectors
- **Hybrid Approach**: Weighted average for optimal relevance
- **Auto-Training**: Models update automatically with new uploads
- **Persistence**: Models saved to disk for fast loading

### Two-Pass LLM System
1. **Pass 1**: Clean up voice transcription errors
   - "file a bow" → "file about"
   - Remove filler words
2. **Pass 2**: Search with clean query, respond to original
   - Better search results
   - Natural conversation flow

### Voice Pipeline
1. Vosk captures audio → real-time transcription
2. Silence detection (2s) or manual trigger
3. LLM cleans up transcript
4. RAG searches embeddings
5. LLM generates response with context
6. TTS speaks response
7. 1.5s delay before resuming listening (prevents AI voice pickup)

## Configuration

### Changing LLM Provider
Edit `backend/services/llm.py`:
```python
# Default: Together AI
# Customize to use OpenAI, Anthropic, or local models
```

### Adjusting Voice Settings
Edit `voicerag/src/hooks/useVoskVoice.js`:
- Line 28-74: Voice selection priority
- Line 210: Silence detection timeout (default: 2000ms)
- Line 281-374: Post-speech delay (default: 1500ms)

### Embedding Dimensions
Edit `backend/services/rag.py`:
```python
embedding_dim = 100  # Adjust as needed
```

## Troubleshooting

### Port Already in Use
```bash
# Windows - Check what's using ports:
netstat -ano | findstr ":8000"
netstat -ano | findstr ":5173"

# Kill process by PID:
taskkill /F /PID <PID>

# macOS/Linux:
lsof -ti:8000 | xargs kill -9
lsof -ti:5173 | xargs kill -9
```

### Voice Recognition Not Working
- Check microphone permissions in browser
- Verify Vosk model is downloaded and extracted
- Check browser console for errors
- Ensure backend is serving `/api/vosk-model` endpoint

### Text-to-Speech Not Working
- Check browser console for "Speech synthesis" logs
- Try different browser (Chrome/Edge recommended)
- Verify system voices are available

### No Context Retrieved
- Check that files are successfully uploaded
- Verify embedding models are trained (check `backend/models/` directory)
- Look for "Searching ALL user files" or "Searching SPECIFIC file" in backend logs

## Project Structure

```
voice-rag/
├── backend/
│   ├── main.py              # FastAPI server
│   ├── services/
│   │   ├── rag.py           # Embedding & retrieval
│   │   ├── llm.py           # LLM integration
│   │   └── db_connector.py  # Database operations
│   ├── models/              # Saved ML models (auto-generated)
│   ├── vosk-model/          # Vosk speech recognition model
│   └── uploads/             # User uploaded files
├── voicerag/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Chat.jsx     # Main chat interface
│   │   │   ├── Login.jsx
│   │   │   └── Signup.jsx
│   │   ├── hooks/
│   │   │   └── useVoskVoice.js  # Voice recognition logic
│   │   └── services/
│   │       └── api.js       # API client
│   └── public/
└── README.md
```

## Security Notes

- API keys and secrets are stored in `.env` files (not committed to git)
- Passwords are hashed with bcrypt
- JWT tokens for authentication
- CORS configured for development (update for production)
- Database credentials encrypted with Fernet

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

[Your chosen license]

## Acknowledgments

- [Vosk](https://alphacephei.com/vosk/) for offline speech recognition
- [Together AI](https://together.ai/) for LLM API
- [ChromaDB](https://www.trychroma.com/) for vector database
- [FastAPI](https://fastapi.tiangolo.com/) for backend framework
- [React](https://react.dev/) for frontend framework

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review the troubleshooting section above

---

Built with voice-first design for natural document interaction.
