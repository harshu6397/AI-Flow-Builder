"""Text nodes: prompt templates, simple transforms and pulling fields out of JSON."""
import json
import re

import regex
from typing import Any, Dict, List, Literal, Optional

from pydantic import Field, model_validator

from app.nodes.base import BaseNode, NodeError, NodeParams, NodeResult, render_template


class PromptTemplateParams(NodeParams):
    template: str = Field(..., description="Text with {placeholders}, e.g. 'Summarise: {text}'")
    output_key: str = Field("prompt", pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")


class PromptTemplateNode(BaseNode):
    type = "prompt_template"
    title = "Prompt template"
    category = "Text"
    description = "Fill a text template with values from the workflow input or earlier nodes."
    Params = PromptTemplateParams
    outputs = ["prompt"]

    async def run(self, params: PromptTemplateParams, context: Dict[str, Any]) -> NodeResult:
        return NodeResult(outputs={params.output_key: render_template(params.template, context)})


class TextTransformParams(NodeParams):
    operation: Literal["trim", "lower", "upper", "replace", "regex_extract", "split", "truncate"]
    field: str = Field("text", description="Which input value to transform")
    output_key: str = Field("text", pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    find: Optional[str] = Field(None, description="replace: text to find")
    replace_with: str = Field("", description="replace: replacement text")
    pattern: Optional[str] = Field(None, max_length=200, description="regex_extract: regular expression")
    separator: str = Field("\n", description="split: separator")
    max_chars: int = Field(500, ge=1, description="truncate: maximum characters")

    @model_validator(mode="after")
    def _check_operation_params(self):
        if self.operation == "replace" and not self.find:
            raise ValueError("'replace' needs 'find'")
        if self.operation == "regex_extract":
            if not self.pattern:
                raise ValueError("'regex_extract' needs 'pattern'")
            try:
                regex.compile(self.pattern)
            except regex.error as exc:
                raise ValueError(f"invalid regex: {exc}") from exc
        return self


class TextTransformNode(BaseNode):
    type = "text_transform"
    title = "Text transform"
    category = "Text"
    description = "Trim, change case, replace, regex-extract, split or truncate text."
    Params = TextTransformParams
    outputs = ["text"]

    async def run(self, params: TextTransformParams, context: Dict[str, Any]) -> NodeResult:
        if params.field not in context:
            raise NodeError(f"Input '{params.field}' not found. Available values: {', '.join(sorted(context))}")
        text = str(context[params.field])
        op = params.operation

        if op == "trim":
            value: Any = text.strip()
        elif op == "lower":
            value = text.lower()
        elif op == "upper":
            value = text.upper()
        elif op == "replace":
            value = text.replace(params.find, params.replace_with)
        elif op == "regex_extract":
            try:
                # timeout stops "catastrophic backtracking" patterns from hanging the server
                matches: List[Any] = regex.findall(params.pattern, text, timeout=1.0)
            except TimeoutError as exc:
                raise NodeError("Regex took too long (over 1s); simplify the pattern") from exc
            value = matches
        elif op == "split":
            value = [part.strip() for part in text.split(params.separator) if part.strip()]
        else:  # truncate
            value = text if len(text) <= params.max_chars else text[: params.max_chars].rstrip() + "…"

        return NodeResult(outputs={params.output_key: value})


class JSONExtractParams(NodeParams):
    field: str = Field("text", description="Input value that contains JSON (e.g. an LLM reply)")
    paths: Dict[str, str] = Field(
        ..., description="Output name -> path in the JSON, e.g. {'title': 'title', 'first_tag': 'tags.0'}"
    )


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class JSONExtractNode(BaseNode):
    type = "json_extract"
    title = "JSON extract"
    category = "Data"
    description = "Parse JSON (code fences from LLM replies are stripped) and pick out fields."
    Params = JSONExtractParams
    outputs = ["<one per path>"]

    async def run(self, params: JSONExtractParams, context: Dict[str, Any]) -> NodeResult:
        if params.field not in context:
            raise NodeError(f"Input '{params.field}' not found. Available values: {', '.join(sorted(context))}")
        raw = context[params.field]
        if isinstance(raw, str):
            try:
                data = json.loads(_FENCE.sub("", raw.strip()))
            except json.JSONDecodeError as exc:
                raise NodeError(f"'{params.field}' is not valid JSON: {exc.msg}") from exc
        else:
            data = raw

        outputs = {}
        for name, path in params.paths.items():
            value: Any = data
            for part in path.split("."):
                if isinstance(value, dict) and part in value:
                    value = value[part]
                elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
                    value = value[int(part)]
                else:
                    raise NodeError(f"Path '{path}' not found in the JSON")
            outputs[name] = value
        return NodeResult(outputs=outputs)
