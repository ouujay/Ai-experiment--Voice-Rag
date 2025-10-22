# VoiceRAG Backend

## Quick Start

### Start the Server

```bash
cd backend
python main.py
```

Server will run on: **http://localhost:8000**

### Test the API

Visit: **http://localhost:8000/docs** for interactive API documentation

Or test with curl:

```bash
curl http://localhost:8000
```

Expected response:
```json
{
  "status": "online",
  "service": "VoiceRAG API",
  "version": "2.0",
  "timestamp": "2025-10-17T..."
}
```

## API Endpoints

### Authentication
- `POST /auth/signup` - Register new user
- `POST /auth/login` - Login
- `GET /auth/me` - Get current user

### Files
- `POST /api/upload` - Upload PDF/DOCX/PPTX

### Chat
- `POST /api/chat` - Chat with your data

### Admin (Organizations)
- `POST /api/admin/connections` - Connect database
- `GET /api/admin/connections` - List connections
- `GET /api/admin/schema/{id}` - Get schema

## Environment Variables

See `.env` file for configuration:
- `DATABASE_URL` - PostgreSQL connection
- `TOGETHER_API_KEY` - AI model API key
- `JWT_SECRET_KEY` - Authentication secret
- `ENCRYPTION_KEY` - Password encryption

## Database

Reset database:
```bash
python create_database.py
python init_tables.py
```

## Troubleshooting

### Can't connect to database
```bash
# Test connection
python create_database.py
```

### Import errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

### Server won't start
- Check PostgreSQL is running
- Check `.env` file exists
- Check all dependencies installed

## Project Structure

```
backend/
├── main.py                 # FastAPI app
├── database.py             # DB connection
├── models.py               # DB models
├── auth.py                 # Authentication
├── .env                    # Config
├── services/
│   ├── file_processor.py   # File extraction
│   ├── rag.py              # Vector DB
│   ├── llm.py              # AI integration
│   └── db_connector.py     # External DBs
```

## Next Steps

1. Start the server: `python main.py`
2. Test endpoints: http://localhost:8000/docs
3. Build frontend (React + Vite)

---

**Status**: ✅ Ready to run!
