"""Run the same cases through a fixed loop or an isolated external agent."""

import hashlib
import importlib.util
import shlex
import shutil
import sys
from pathlib import Path
from tempfile import mkdtemp

from inspect_ai import Task
from inspect_ai.agent import AgentState, BridgedToolsSpec, sandbox_agent_bridge
from inspect_ai.dataset import Sample
from inspect_ai.model import ChatMessageSystem, ModelOutput
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
from inspect_ai.solver import solver
from inspect_ai.tool import ContentText, Tool, ToolDef, mcp_server_stdio
from inspect_ai.util import sandbox

from iroda import SEED
from iroda_bench.provenance import (
    MODEL_HARNESS,
    check_harness,
    docker_info,
    host_info,
    image_info,
    source_info,
)
from iroda_bench.scoring import AnswerTask, InsertTask, load_tasks, score

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "iroda_bench" / "tasks.jsonl"
SYSTEM_PROMPT = "Az IRODA eszközeivel oldd meg a feladatot. Magyarul válaszolj."
# Keep the end of long stderr output. The sandbox already caps it at 10 MiB.
STDERR_LIMIT = 1_000_000
REFERENCE_COMMAND = "python /app/example_agent.py"
# Ready-made agent CLIs in harnesses/, each with its own image and Compose file.
BUNDLED_HARNESSES = (
    "codex",
    "claude-code",
    "gemini-cli",
    "opencode",
    "qwen-code",
    "goose",
    "grok-build",
    "dsh",
    "pi",
    "freehand",
)
BUNDLED_COMMAND = "iroda-agent"
# The bridge translates these model APIs with an optional SDK on the host.
BRIDGE_SDKS = {"claude-code": "anthropic", "gemini-cli": "google.genai"}


def default_command(harness: str) -> str:
    """The agent command for a harness name when none is given."""
    return BUNDLED_COMMAND if harness in BUNDLED_HARNESSES else REFERENCE_COMMAND


def harness_compose(harness: str) -> Path:
    """The Compose file of a bundled harness, or the reference agent's."""
    if harness in BUNDLED_HARNESSES:
        return ROOT / "harnesses" / harness / "compose.yaml"
    return ROOT / "environment" / "compose.yaml"


def check_bridge_sdk(harness: str) -> None:
    module = BRIDGE_SDKS.get(harness)
    if module is not None and importlib.util.find_spec(module) is None:
        raise ValueError(
            f"The {harness} harness needs the {module.split('.')[0]} SDK on the "
            "host for the model bridge. Run with `uv run --locked --extra providers`."
        )


@solver
def copy_database():
    async def setup(state, generate):
        directory = Path(mkdtemp(prefix="iroda-"))
        state.store.set("database", str(directory / "run.db"))
        shutil.copyfile(SEED, directory / "run.db")
        return state

    return setup


async def cleanup_database(state):
    database = state.store.get("database")
    if database is not None:
        shutil.rmtree(Path(database).parent)


def mcp_config(bridge) -> str:
    """The bridge's MCP endpoint, at the IPv4 loopback address the model proxy uses.

    The bridge names it `localhost`, which can resolve to `::1` first where the
    container has IPv6, and some agent clients do not fall back to 127.0.0.1.
    """
    config = bridge.mcp_server_configs[0]
    url = config.url.replace("//localhost:", "//127.0.0.1:", 1)
    return config.model_copy(update={"url": url}).model_dump_json(exclude_none=True)


def plain_text(tool: Tool) -> Tool:
    """Return a bridged tool's text content as one string.

    The bridge serializes a list of content parts as a JSON array, and its MCP
    proxy then reports that array as `structuredContent`, which must be an
    object. Strict MCP clients such as Gemini CLI reject the result, and the
    others see the JSON-encoded content list instead of the tool's text. The
    IRODA tools return one JSON object as text, as in model mode.
    """
    tool_def = ToolDef(tool)

    async def execute(**arguments):
        result = await tool_def.tool(**arguments)
        if isinstance(result, list) and all(
            isinstance(part, ContentText) for part in result
        ):
            return "\n".join(part.text for part in result)
        return result

    return ToolDef(
        execute,
        name=tool_def.name,
        description=tool_def.description,
        parameters=tool_def.parameters,
        parallel=tool_def.parallel,
    ).as_tool()


@solver
def run_agent(cases: dict[str, AnswerTask | InsertTask], command: str | None):
    argv = shlex.split(command) if command is not None else None
    if argv == []:
        raise ValueError("Agent command must contain an executable.")

    async def solve(state, generate):
        args = [str(ROOT / "mcp_server.py"), "--adatbazis", state.store.get("database")]
        if isinstance(cases[state.sample_id], InsertTask):
            args.append("--irhato")

        async with mcp_server_stdio(
            name="iroda", command=sys.executable, args=args
        ) as office:
            tools = await office.tools()
            if argv is None:
                state.messages.insert(0, ChatMessageSystem(content=SYSTEM_PROMPT))
                state.tools = tools
                return await generate(
                    state, tool_calls="loop", parallel_tool_calls=False
                )

            agent_state = AgentState(messages=list(state.messages))
            async with sandbox_agent_bridge(
                agent_state,
                bridged_tools=[
                    BridgedToolsSpec(
                        name="iroda",
                        tools=[plain_text(tool) for tool in tools],
                        require_proposal=False,
                    )
                ],
            ) as bridge:
                result = await sandbox().exec(
                    argv,
                    input=cases[state.sample_id].prompt,
                    env={
                        "IRODA_MCP_CONFIG": mcp_config(bridge),
                        "OPENAI_BASE_URL": f"http://127.0.0.1:{bridge.port}/v1",
                        "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{bridge.port}",
                        "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{bridge.port}/v1beta",
                        "IRODA_MODEL": "inspect",
                    },
                    timeout=110,
                    timeout_retry=False,
                )
                await record_agent(state, result)
                if not result.success:
                    raise RuntimeError(
                        f"Agent command failed ({result.returncode}): {result.stderr[-2000:]}"
                    )
                state.messages = list(bridge.state.messages)
                state.output = ModelOutput.from_content(
                    str(state.model), result.stdout.strip()
                )
                state.messages.append(state.output.message)
                return state

    return solve


async def record_agent(state, result) -> None:
    """Keep the executable's exit status, stderr and image with the trial."""
    stderr = result.stderr
    truncated = len(stderr) > STDERR_LIMIT
    if truncated:
        stderr = stderr[-STDERR_LIMIT:]
    image = await image_info(sandbox())
    state.metadata["agent"] = {
        "returncode": result.returncode,
        "stderr": stderr,
        "stderr_truncated": truncated,
        "image": image,
    }


@scorer(metrics=[accuracy()])
def office_score(cases: dict[str, AnswerTask | InsertTask]):
    async def evaluate(state, target):
        passed, detail = score(
            cases[state.sample_id],
            state.output.completion,
            SEED,
            Path(state.store.get("database")),
        )
        return Score(value=CORRECT if passed else INCORRECT, explanation=detail)

    return evaluate


def run_metadata(command: str | None, harness: str) -> dict:
    metadata = {
        "seed_sha256": hashlib.sha256(SEED.read_bytes()).hexdigest(),
        "tasks_sha256": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
        "mode": "model" if command is None else "agent",
        "harness": harness,
        "source": source_info(ROOT),
        "host": host_info(),
    }
    if command is not None:
        metadata["command"] = command
        metadata["docker"] = docker_info()
    return metadata


def make_task(command: str | None = None, harness: str | None = None) -> Task:
    if command is None:
        if harness not in (None, MODEL_HARNESS):
            raise ValueError("Model mode always uses the fixed IRODA loop.")
        harness = MODEL_HARNESS
    else:
        harness = check_harness("reference" if harness is None else harness)
        check_bridge_sdk(harness)
    cases = {case.id: case for case in load_tasks(DATASET)}
    return Task(
        dataset=[
            Sample(id=case.id, input=case.prompt, metadata={"kind": case.kind})
            for case in cases.values()
        ],
        setup=copy_database(),
        solver=run_agent(cases, command),
        scorer=office_score(cases),
        cleanup=cleanup_database,
        sandbox=("docker", str(harness_compose(harness)))
        if command is not None
        else None,
        metadata=run_metadata(command, harness),
        time_limit=120,
        turn_limit=20,
        version="0.1.0",
    )
