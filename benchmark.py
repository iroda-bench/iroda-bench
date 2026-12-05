"""Inspect CLI entry points for the two IRODA benchmark modes."""

from inspect_ai import task

from iroda_bench.runner import default_command, make_task


@task
def model_benchmark():
    """Compare models using the same tool-calling loop."""
    return make_task()


@task
def agent_benchmark(command: str | None = None, harness: str = "reference"):
    """Evaluate a complete agent command inside a Docker sandbox.

    `harness` labels the agent build and command in the log and names its log
    folder. Give each distinct image or command its own name. A bundled harness
    name (codex, claude-code, gemini-cli, opencode) selects its image and
    command from harnesses/. Otherwise the default is the reference agent.
    """
    return make_task(command=command or default_command(harness), harness=harness)
