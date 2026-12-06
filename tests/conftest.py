import os

# Settings are read at import time, so set test values before importing the app.
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-16-chars")
os.environ["REDIS_URL"] = ""
os.environ["OPENAI_API_KEY"] = "test-key"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

from app.core.database import close_mongo_connection, connect_to_mongo  # noqa: E402
from app.llm import client as llm_client  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture
async def client():
    await connect_to_mongo(AsyncMongoMockClient())
    app = create_app(use_lifespan=False)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        yield http
    await close_mongo_connection()


@pytest.fixture
def fake_llm(monkeypatch):
    """Replace real provider calls: the reply echoes the prompt so tests can check it."""
    calls = []

    async def fake_chat(provider, messages, model=None, temperature=0.7, max_tokens=512, timeout=60.0):
        calls.append({"provider": provider, "messages": messages})
        return llm_client.LLMResult(
            text=f"LLM says: {messages[-1]['content']}", provider=provider, model=model or "fake-model",
            prompt_tokens=10, completion_tokens=5,
        )

    monkeypatch.setattr(llm_client, "chat", fake_chat)
    return calls


async def make_user(client: AsyncClient, email: str = "harsh@example.com") -> dict:
    response = await client.post(
        "/api/v1/register", json={"email": email, "username": email.split("@")[0], "password": "password123"}
    )
    assert response.status_code == 201, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


SUMMARY_WORKFLOW = {
    "name": "Summarise then translate",
    "nodes": [
        {"id": "prompt", "type": "prompt_template", "params": {"template": "Summarise: {text}"}},
        {"id": "summarise", "type": "llm", "params": {"provider": "openai", "prompt": "{prompt}"}},
        {"id": "clean", "type": "text_transform", "params": {"operation": "trim"}},
    ],
    "edges": [{"source": "prompt", "target": "summarise"}, {"source": "summarise", "target": "clean"}],
}
