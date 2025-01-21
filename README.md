# AI Flow Builder

A powerful workflow builder for AI components with FastAPI backend.

## Features

- User Authentication & Authorization
- Component Management
- Workflow Management
- LLM Integration with Ollama
- Real-time Execution
- MongoDB for Data Storage
- Redis for Caching

## Prerequisites

- Docker
- Docker Compose

## Quick Start

1. Clone the repository:
```bash
git clone <repository-url>
cd intagram_post_creator
```

2. Create a `.env` file:
```bash
cp .env.example .env
```

3. Update the environment variables in `.env` file:
```env
# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=11520

# Database
MONGODB_URL=mongodb://mongodb:27017
DATABASE_NAME=aiflowbuilder

# Redis
REDIS_URL=redis://redis:6379
```

4. Start the application using Docker Compose:
```bash
docker-compose up -d
```

The application will be available at `http://localhost:8000`

## Services

- FastAPI Application: `http://localhost:8000`
- MongoDB: `localhost:27017`
- Redis: `localhost:6379`
- Ollama: `http://localhost:11434`

## API Documentation

Once the application is running, you can access:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Development

To run the application in development mode:

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop all services
docker-compose down
```

## Testing

```bash
# Run tests
docker-compose exec app pytest

# Run tests with coverage
docker-compose exec app pytest --cov=app
```

## Project Structure

```
.
├── app/
│   ├── api/
│   │   └── v1/
│   ├── constants/
│   ├── core/
│   ├── handlers/
│   ├── models/
│   ├── schemas/
│   └── services/
├── tests/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a new Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
