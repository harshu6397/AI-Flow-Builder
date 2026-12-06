"""Building blocks for workflow nodes.

A node type is ordinary Python code with a typed `Params` model. Users choose a
node type and give it params; they never send code to the server. That is what
keeps workflows safe to run.
"""
import re
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict, List, Type

from pydantic import BaseModel, ConfigDict


class NodeError(Exception):
    """A node failed in an expected way; the message is shown in the run trace."""


class NodeParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


@dataclass
class NodeResult:
    outputs: Dict[str, Any]
    meta: Dict[str, Any] = field(default_factory=dict)


class BaseNode:
    type: ClassVar[str]
    title: ClassVar[str]
    category: ClassVar[str]
    description: ClassVar[str]
    Params: ClassVar[Type[NodeParams]] = NodeParams
    outputs: ClassVar[List[str]] = []

    async def run(self, params: NodeParams, context: Dict[str, Any]) -> NodeResult:  # pragma: no cover
        raise NotImplementedError

    @classmethod
    def describe(cls) -> Dict[str, Any]:
        return {
            "type": cls.type,
            "title": cls.title,
            "category": cls.category,
            "description": cls.description,
            "params_schema": cls.Params.model_json_schema(),
            "outputs": cls.outputs,
        }


# {name} or {name.key} placeholders; {{ and }} are literal braces.
_PLACEHOLDER = re.compile(r"\{\{|\}\}|\{([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*)\}")


def render_template(template: str, context: Dict[str, Any]) -> str:
    """Fill {placeholders} from the context.

    Only plain dictionary lookups are allowed (no attribute access, no format
    specs), so a template can never reach into Python objects.
    """
    missing: List[str] = []

    def replace(match: re.Match) -> str:
        token = match.group(0)
        if token == "{{":
            return "{"
        if token == "}}":
            return "}"
        value: Any = context
        for part in match.group(1).split("."):
            if isinstance(value, dict) and part in value:
                value = value[part]
            elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
                value = value[int(part)]
            else:
                missing.append(match.group(1))
                return token
        return value if isinstance(value, str) else _to_text(value)

    rendered = _PLACEHOLDER.sub(replace, template)
    if missing:
        available = ", ".join(sorted(context)) or "none"
        raise NodeError(
            f"Template needs {', '.join(sorted(set(missing)))} but it was not provided. "
            f"Available values: {available}"
        )
    return rendered


def _to_text(value: Any) -> str:
    import json

    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(value)
