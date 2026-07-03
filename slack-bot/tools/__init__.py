"""Tool registry with auto-discovery."""

import importlib
import pkgutil
from pathlib import Path

from tools.base import Tool


class ToolRegistry:
    """Registry of available tools with auto-discovery."""

    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self._discover_tools()

    def _discover_tools(self):
        """Auto-discover tools in the tools package."""
        tools_dir = Path(__file__).parent
        for importer, modname, ispkg in pkgutil.iter_modules([str(tools_dir)]):
            if modname.startswith("_") or modname in ("base",):
                continue
            try:
                module = importlib.import_module(f"tools.{modname}")
                # Look for Tool subclasses in the module
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, Tool)
                        and attr is not Tool
                    ):
                        instance = attr()
                        self._tools[instance.name] = instance
            except Exception as e:
                # Log but don't fail if a tool module has an error
                import logging
                logging.getLogger(__name__).warning(
                    "Failed to load tool module %s: %s", modname, e
                )

    def get(self, name: str) -> Tool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_definitions(self) -> list[dict]:
        """Get all tool definitions for the LLM."""
        return [tool.get_definition() for tool in self._tools.values()]

    def get_all(self) -> dict[str, Tool]:
        """Get all registered tools."""
        return self._tools
