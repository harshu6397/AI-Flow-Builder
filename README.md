# AI Flow Builder Backend

A FastAPI-based backend system for building and managing AI workflows, similar to Flowise AI.

## Features

- Visual workflow builder API
- LLM integration support
- Component management
- Workflow execution engine
- User authentication and authorization
- Workflow persistence and management

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configurations
```

4. Run the application:
```bash
uvicorn app.main:app --reload
```

## Project Structure

```
app/
├── api/            # API routes
├── core/           # Core configurations
├── models/         # Database models
├── schemas/        # Pydantic schemas
├── services/       # Business logic
└── utils/          # Utility functions
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
