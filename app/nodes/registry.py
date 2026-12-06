"""The list of node types a workflow may use. Adding a node type means writing a
class and registering it here; nothing outside this list can run."""
from typing import Dict, List, Type

from app.nodes.base import BaseNode
from app.nodes.llm import LLMNode
from app.nodes.text import JSONExtractNode, PromptTemplateNode, TextTransformNode

NODE_TYPES: Dict[str, Type[BaseNode]] = {
    node.type: node for node in (PromptTemplateNode, LLMNode, TextTransformNode, JSONExtractNode)
}


def get_node_type(type_name: str) -> Type[BaseNode]:
    return NODE_TYPES[type_name]


def describe_node_types() -> List[dict]:
    return [node.describe() for node in NODE_TYPES.values()]
