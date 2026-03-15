# RAG System - Appliance Manual Q&A

A Retrieval-Augmented Generation (RAG) system that answers questions about PDF manuals using:
- **Ollama** (local LLM) for embeddings and chat
- **ChromaDB** for vector storage
- **FastAPI** for the web API
- **Python** backend with a simple HTML frontend

**Will it work for anyone who clones this?** Yes. The only thing they need to install separately is **Ollama** (and pull two models). Everything else is `pip install -r requirements.txt` and run two commands. No API keys, no cloud services.

---

## Quick Start (Web UI)

1. **Install Ollama** from https://ollama.com/download and run it. Then pull the models:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.2
   ```
2. **Install Python deps** (from the repo root):
   ```bash
   pip install -r requirements.txt
   ```
3. **Start backend** (Terminal 1):
   ```bash
   cd backend
   python -m uvicorn app:app --host 127.0.0.1 --port 8000
   ```
4. **Start frontend** (Terminal 2):
   ```bash
   cd frontend
   python -m http.server 8080
   ```
5. **Open in browser:** http://localhost:8080 — upload a PDF, then ask questions.

---

## Prerequisites

### 1. Install Ollama

Download and install Ollama from: https://ollama.ai/

After installation, start the Ollama service (it should run automatically).

### 2. Pull Required Models

The system uses two Ollama models:
- `nomic-embed-text` - for generating embeddings
- `llama3.2` - for generating answers

Run these commands to download the models:

```bash
ollama pull nomic-embed-text
ollama pull llama3.2
```

**Note:** The first time you pull these models, it may take a while depending on your internet connection.

### 3. Install Python Dependencies

Make sure you have Python 3.8+ installed, then:

```bash
pip install -r requirements.txt
```

## Running the RAG System

You have **two options** to test the RAG system:

### Option 1: CLI Demo (Quick Test)

This is the simplest way to test the system from the command line:

```bash
cd backend
python rag_demo.py --manual path/to/your/manual.pdf --manual-id my_manual
```

**Example:**
```bash
python rag_demo.py --manual ../sample_manual.pdf --manual-id washing_machine
```

**Interactive Mode:**
After indexing, you'll be prompted to ask questions. Type `exit` or `quit` to stop.

**With a Question:**
```bash
python rag_demo.py --manual path/to/manual.pdf --manual-id my_manual --question "How do I turn it on?"
```

### Option 2: Web Server (Full UI)

This runs a FastAPI server with a web interface:

#### Step 1: Start the Backend Server

```bash
cd backend
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

The server will be available at: `http://127.0.0.1:8000`

#### Step 2: Open the Frontend

Open `frontend/index.html` in your web browser, or serve it with a simple HTTP server:

```bash
# Using Python's built-in server
cd frontend
python -m http.server 8080
```

Then open: `http://localhost:8080`

#### Step 3: Use the Web Interface

1. **Upload a Manual**: Click "Choose PDF manual", select a PDF file, optionally set a manual ID, then click "Upload & Index"
2. **Ask Questions**: Enter your question in the text area and click "Ask"

## API Endpoints

If you prefer to use the API directly:

- `GET /health` - Health check
- `GET /manuals` - List all indexed manual IDs
- `POST /upload_manual` - Upload and index a PDF manual
- `POST /ask` - Ask a question about an indexed manual

**Example API Usage:**

```bash
# Upload a manual
curl -X POST "http://127.0.0.1:8000/upload_manual" \
  -F "file=@manual.pdf" \
  -F "manual_id=my_manual"

# Ask a question
curl -X POST "http://127.0.0.1:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"manual_id": "my_manual", "question": "How do I turn it on?", "top_k": 5}'
```

## Testing Checklist

1. ✅ Ollama is installed and running
2. ✅ Models are pulled: `nomic-embed-text` and `llama3.2`
3. ✅ Python dependencies installed
4. ✅ Have a PDF manual ready to test
5. ✅ Run either CLI demo or web server
6. ✅ Upload/index a manual
7. ✅ Ask questions and verify answers

## Troubleshooting

### "Failed to reach Ollama"
- Make sure Ollama is running: `ollama serve` (or check if it's running as a service)
- Verify Ollama is accessible: `curl http://localhost:11434/api/tags`

### "Model not found"
- Pull the required models: `ollama pull nomic-embed-text` and `ollama pull llama3.2`

### Import errors
- Make sure you're in the correct directory when running scripts
- Install dependencies: `pip install -r requirements.txt`

### ChromaDB errors
- ChromaDB will create its database automatically in the `backend/chroma_db` directory
- If you encounter issues, you can delete this directory to start fresh

## Project Structure

```
.
├── backend/
│   ├── app.py              # FastAPI web server
│   ├── rag_demo.py         # CLI demo script
│   ├── rag_pipeline.py     # Main RAG pipeline logic
│   ├── models/
│   │   └── schemas.py      # Pydantic models
│   └── services/
│       ├── chunker.py      # Text chunking
│       ├── ollama_client.py # Ollama API client
│       ├── pdf_loader.py   # PDF text extraction
│       └── vector_store.py # ChromaDB operations
├── frontend/
│   ├── index.html          # Web UI
│   └── main.js             # Frontend JavaScript
└── requirements.txt        # Python dependencies
```

## Configuration

You can modify the models used in `backend/services/ollama_client.py`:
- `EMBEDDING_MODEL` - currently `"nomic-embed-text"`
- `CHAT_MODEL` - currently `"llama3.2"`

Make sure the models you choose are available in Ollama.



