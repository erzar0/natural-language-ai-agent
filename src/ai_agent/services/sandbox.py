import logging
from typing import Any

from e2b_code_interpreter import Sandbox

from ai_agent.config import settings

logger = logging.getLogger(__name__)


class CodeExecutionSandbox:
    """Wrapper for E2B Code Interpreter sandbox to execute python code safely."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.e2b_api_key

    def execute_code(self, code: str) -> dict[str, Any]:
        """Execute Python code inside E2B sandbox and return results.

        Args:
            code: The python code string to run.
        """
        if not self.api_key:
            logger.warning("E2B_API_KEY is not configured. Execution will fail.")

        logger.info("Starting E2B Sandbox...")
        # Sandbox automatically reads the api_key parameter or uses E2B_API_KEY env var
        with Sandbox(api_key=self.api_key) as sandbox:  # pyrefly: ignore
            logger.info("Executing code in sandbox...")
            execution = sandbox.run_code(code)

            return {
                "stdout": execution.logs.stdout,
                "stderr": execution.logs.stderr,
                "results": [
                    {
                        "text": getattr(res, "text", str(res)),
                        "type": getattr(res, "type", "text"),
                    }
                    for res in execution.results
                ],
                "error": (
                    {
                        "name": execution.error.name,
                        "value": execution.error.value,
                        "traceback": execution.error.traceback,
                    }
                    if execution.error
                    else None
                ),
            }
