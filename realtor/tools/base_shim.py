"""
Lightweight shim providing Tool base class and ToolRegistry.

Compatible with Python 3.9+. Imports the nanobot Tool ABC directly,
and provides a compatible ToolRegistry implementation that mirrors
the BusinessBot one without requiring Python 3.10+ union syntax.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Optional, Dict, List

_BB_DIR = Path(__file__).resolve().parents[2] / "BusinessBot"


def _import_from_file(module_name: str, file_path: Path):
    """Import a single module from a file path without triggering package __init__.py."""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


# Import just the base Tool class (base.py is 3.9-compatible)
_base_mod = _import_from_file(
    "nanobot.agent.tools.base",
    _BB_DIR / "nanobot" / "agent" / "tools" / "base.py",
)
Tool = _base_mod.Tool


class ToolRegistry:
    """
    Python 3.9-compatible tool registry, mirrors nanobot ToolRegistry.
    """

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        self._tools.pop(name, None)

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def has(self, name: str) -> bool:
        return name in self._tools

    def get_definitions(self) -> List[Dict[str, Any]]:
        return [tool.to_schema() for tool in self._tools.values()]

    async def execute(self, name: str, params: Dict[str, Any]) -> str:
        _HINT = "\n\n[Analyze the error above and try a different approach.]"
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found. Available: {', '.join(self.tool_names)}"
        try:
            errors = tool.validate_params(params)
            if errors:
                return f"Error: Invalid parameters for tool '{name}': " + "; ".join(errors) + _HINT
            result = await tool.execute(**params)
            if isinstance(result, str) and result.startswith("Error"):
                return result + _HINT
            return result
        except Exception as e:
            return f"Error executing {name}: {str(e)}" + _HINT

    @property
    def tool_names(self) -> List[str]:
        return list(self._tools.keys())

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools
