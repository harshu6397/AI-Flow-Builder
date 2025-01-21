from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.api.v1 import auth, workflows, components, templates

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="A FastAPI-based backend system for building and managing AI workflows",
    version=settings.PROJECT_VERSION
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database events
@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Welcome to AI Flow Builder API",
        "docs": "/docs",
        "redoc": "/redoc"
    }

# Include routers
app.include_router(auth.router, prefix=settings.API_V1_STR, tags=["Authentication"])
app.include_router(workflows.router, prefix=settings.API_V1_STR, tags=["Workflows"])
app.include_router(components.router, prefix=settings.API_V1_STR, tags=["Components"])
app.include_router(templates.router, prefix=settings.API_V1_STR, tags=["Templates"])
