"""Tool base class and result type."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolResult:
    """Result from a tool execution."""
    success: bool
    data: Any
    error: str | None = None


class Tool(ABC):
    """Base class for tools."""

    name: str = ""
    description: str = ""

    @abstractmethod
    async def execute(self, params: dict) -> ToolResult:
        """Execute the tool with the given parameters.

        Args:
            params: Parameters extracted from the LLM's tool call.

        Returns:
            ToolResult with success/failure and data or error.
        """
        ...

    def get_definition(self) -> dict:
        """Get the tool definition for the LLM function calling."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.get_schema(),
            },
        }

    def get_schema(self) -> dict:
        """Get the JSON Schema for the tool's parameters."""
        # Default: accept any parameters as a generic object
        return {
            "type": "object",
            "properties": {},
            "required": [],
        }
