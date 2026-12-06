from fastapi import APIRouter

from app.core.config import settings
from app.core.errors import envelope
from app.llm.client import DEFAULT_MODELS, configured_providers
from app.nodes.registry import describe_node_types

router = APIRouter(tags=["Meta"])


@router.get("/health")
async def health():
    return envelope(True, "ok", {"version": settings.PROJECT_VERSION})


@router.get("/nodes")
async def node_types():
    """Node types a workflow can use, with the JSON schema of their params."""
    return envelope(True, "Node types", describe_node_types())


@router.get("/providers")
async def providers():
    """LLM providers that have credentials configured on this server."""
    return envelope(True, "Providers", {"available": configured_providers(), "default_models": DEFAULT_MODELS})
