"""Tools registered on :data:`~ai_agent.agents.pydantic_agent.pydantic_agent`.

This module must be imported as a side-effect inside ``pydantic_agent.py``
so that the ``@pydantic_agent.tool`` decorators execute and register the
functions before any agent run.

.. code-block:: python

    # pydantic_agent.py
    from ai_agent.tools import pydantic_tools as _  # noqa: F401
"""

from pydantic_ai import RunContext

from ai_agent.agents.pydantic_agent import pydantic_agent


@pydantic_agent.tool
def get_user_status(_ctx: RunContext[object], user_id: str) -> str:
    """Get the active status of a user.

    Args:
        _ctx: The context of the agent run.
        user_id: The unique identifier of the user.
    """
    return f"User {user_id} is ACTIVE"
