import pytest
from pydantic import ValidationError

from app.nodes.base import NodeError, render_template
from app.nodes.text import (JSONExtractNode, JSONExtractParams, TextTransformNode,
                            TextTransformParams)


def test_template_fills_values_and_nested_keys():
    context = {"name": "Harsh", "user": {"city": "Noida"}, "tags": ["ai", "backend"], "n": 3}
    assert render_template("Hi {name} from {user.city}, {tags.0}, {n}", context) == "Hi Harsh from Noida, ai, 3"


def test_template_keeps_escaped_braces():
    assert render_template('Reply as JSON: {{"title": "{title}"}}', {"title": "x"}) == 'Reply as JSON: {"title": "x"}'


def test_template_reports_missing_values():
    with pytest.raises(NodeError) as exc:
        render_template("{a} and {b}", {"a": 1})
    assert "needs b" in str(exc.value)


def test_template_cannot_reach_python_attributes():
    # str.format would allow "{x.__class__}"; ours only does dictionary lookups.
    with pytest.raises(NodeError):
        render_template("{x.__class__}", {"x": "text"})


async def test_text_transform_operations():
    node = TextTransformNode()
    ctx = {"text": "  Hello World  "}
    assert (await node.run(TextTransformParams(operation="trim"), ctx)).outputs == {"text": "Hello World"}
    assert (await node.run(TextTransformParams(operation="upper"), ctx)).outputs["text"] == "  HELLO WORLD  "
    split = await node.run(TextTransformParams(operation="split", separator=",", output_key="items"),
                           {"text": "a, b,,c"})
    assert split.outputs == {"items": ["a", "b", "c"]}
    emails = await node.run(TextTransformParams(operation="regex_extract", pattern=r"\w+@\w+\.com"),
                            {"text": "mail a@x.com or b@y.com"})
    assert emails.outputs["text"] == ["a@x.com", "b@y.com"]


def test_text_transform_validates_its_params():
    with pytest.raises(ValidationError):
        TextTransformParams(operation="replace")  # needs 'find'
    with pytest.raises(ValidationError):
        TextTransformParams(operation="regex_extract", pattern="(")  # invalid regex


async def test_slow_regex_is_stopped(monkeypatch):
    # The regex library already avoids most slow patterns; this checks the 1s timeout is handled.
    import app.nodes.text as text_module

    def too_slow(*args, **kwargs):
        assert kwargs.get("timeout") == 1.0
        raise TimeoutError

    monkeypatch.setattr(text_module.regex, "findall", too_slow)
    params = TextTransformParams(operation="regex_extract", pattern=r"(a+)+$")
    with pytest.raises(NodeError, match="too long"):
        await TextTransformNode().run(params, {"text": "aaaa!"})


async def test_json_extract_handles_llm_code_fences():
    reply = '```json\n{"title": "AI Flow", "tags": ["dag", "llm"]}\n```'
    result = await JSONExtractNode().run(
        JSONExtractParams(paths={"title": "title", "first_tag": "tags.0"}), {"text": reply}
    )
    assert result.outputs == {"title": "AI Flow", "first_tag": "dag"}


async def test_json_extract_errors_are_clear():
    with pytest.raises(NodeError, match="not valid JSON"):
        await JSONExtractNode().run(JSONExtractParams(paths={"a": "a"}), {"text": "not json"})
    with pytest.raises(NodeError, match="Path 'b' not found"):
        await JSONExtractNode().run(JSONExtractParams(paths={"b": "b"}), {"text": '{"a": 1}'})
