# AgenticJobHunt Backend

FastAPI + LangGraph multi-agent backend for profile analysis and job matching.

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp ../.env.example ../.env
# Set OPENAI_API_KEY in .env
uvicorn app.main:app --reload --port 8000
```

## API Docs

- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health
