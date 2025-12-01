from qwen_agent.tools import TOOL_REGISTRY

from .gui import CustWebUI
from .base_ext import AgentDescriber
from .tools import ExternalApiTool

__all__ = [
    'CustWebUI', 'AgentDescriber'
]

def register_external_api_as_tool(name, allow_overwrite=False):
    if name in TOOL_REGISTRY and not allow_overwrite:
        return
    TOOL_REGISTRY[name] = ExternalApiTool