"""Register all custom real estate tools with the nanobot tool registry."""

from realtor.tools.base_shim import ToolRegistry
from realtor.tools import (
    LeadStoreTool,
    PropertyStoreTool,
    AgentStoreTool,
    LeadScorerTool,
    ShowingSchedulerTool,
    FollowUpTool,
    AnalyticsTool,
)


def register_realtor_tools(registry: ToolRegistry) -> None:
    """Register all real estate tools with the given registry."""
    tools = [
        LeadStoreTool(),
        PropertyStoreTool(),
        AgentStoreTool(),
        LeadScorerTool(),
        ShowingSchedulerTool(),
        FollowUpTool(),
        AnalyticsTool(),
    ]
    for tool in tools:
        registry.register(tool)
        print(f"  Registered tool: {tool.name}")
    print(f"Total custom tools registered: {len(tools)}")


if __name__ == "__main__":
    # Test registration
    reg = ToolRegistry()
    register_realtor_tools(reg)
    print(f"\nAll tools: {reg.tool_names}")
    print("\nTool schemas:")
    for defn in reg.get_definitions():
        fn = defn["function"]
        print(f"  {fn['name']}: {fn['description'][:80]}...")
