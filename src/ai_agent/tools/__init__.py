"""Agent tool implementations.

Each module in this package contains the ``@agent.tool``-decorated functions
for one agent.  The modules must be imported as side-effects by their
respective agent modules so that the decorators run and register the tools
before any agent invocation occurs.

Import pattern in agent files::

    from ai_agent.tools import planner_tools as _  # noqa: F401  (side-effect)
"""
