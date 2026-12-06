from typing import Any, Dict, Literal, Optional

from pydantic import Field

from app.core.config import settings
from app.llm import client as llm_client
from app.nodes.base import BaseNode, NodeError, NodeParams, NodeResult, render_template


class LLMParams(NodeParams):
    provider: Literal["openai", "groq", "mistral", "ollama"] = "openai"
    model: Optional[str] = Field(None, description="Leave empty for the provider's default model")
    prompt: str = Field("{prompt}", description="User message. Use {placeholders} for values from earlier nodes")
    system: Optional[str] = Field(None, description="Optional system message (also supports {placeholders})")
    temperature: float = Field(0.7, ge=0, le=2)
    max_tokens: int = Field(512, ge=1, le=4096)


class LLMNode(BaseNode):
    type = "llm"
    title = "LLM"
    category = "AI"
    description = "Send a prompt to OpenAI, Groq, Mistral or a local Ollama model."
    Params = LLMParams
    outputs = ["text"]

    async def run(self, params: LLMParams, context: Dict[str, Any]) -> NodeResult:
        messages = []
        if params.system:
            messages.append({"role": "system", "content": render_template(params.system, context)})
        messages.append({"role": "user", "content": render_template(params.prompt, context)})

        try:
            result = await llm_client.chat(
                provider=params.provider,
                model=params.model,
                messages=messages,
                temperature=params.temperature,
                max_tokens=params.max_tokens,
                timeout=settings.NODE_TIMEOUT_SECONDS,
            )
        except llm_client.LLMError as exc:
            raise NodeError(str(exc)) from exc

        return NodeResult(
            outputs={"text": result.text},
            meta={
                "provider": result.provider,
                "model": result.model,
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "cached": result.cached,
            },
        )
