"""Bundled agent harnesses: setup checks and end-to-end runs with a scripted model.

The `harness` runs build each CLI image, which needs the npm registry. Run them
with `uv run --locked --extra providers pytest -m harness`.
"""

import asyncio
import json
import re
import shlex
import shutil
import subprocess
from tempfile import mkdtemp

import pytest
import yaml
from inspect_ai import eval
from inspect_ai.model import (
    ChatCompletionChoice,
    ChatMessageAssistant,
    ModelOutput,
    get_model,
)
from inspect_ai.tool import ContentText, ToolCall, ToolDef, tool

from iroda import SEED, Iroda
from iroda_bench.runner import (
    BRIDGE_SDKS,
    BUNDLED_COMMAND,
    BUNDLED_HARNESSES,
    DATASET,
    REFERENCE_COMMAND,
    ROOT,
    default_command,
    harness_compose,
    make_task,
    mcp_config,
    plain_text,
)
from iroda_bench.scoring import load_tasks
from mcp_server import make_server

# Tools a harness may offer besides the IRODA tools. Each one stays inside the
# conversation (planning, to-do lists, MCP plumbing). A CLI upgrade that adds a
# shell, file, web or subagent tool fails the run until the wrapper removes it.
INTERNAL_TOOLS = {
    "codex": {
        "list_mcp_resources",
        "list_mcp_resource_templates",
        "read_mcp_resource",
        "request_user_input",
        "get_goal",
        "create_goal",
        "update_goal",
    },
    "claude-code": {"DeferredToolPlaceholder"},
    "gemini-cli": {"update_topic", "enter_plan_mode"},
    "opencode": {"todowrite"},
    "dsh": {
        "list_mcp_resources",
        "list_mcp_resource_templates",
        "read_mcp_resource",
        "todo_write",
        "get_goal",
        "create_goal",
        "update_goal",
    },
    "qwen-code": {"tool_search", "tool_call"},
    # Goose 1.61.1 has no switch for its bundled skills. They only return
    # instructions, and the shell and web tools they would use are off.
    "goose": {"load_skill"},
    "grok-build": {
        "todo_write",
        "enter_plan_mode",
        "exit_plan_mode",
        "ask_user_question",
        "session_title",
    },
    "pi": set(),
    "freehand": set(),
}
# Freehand's only tool is a shell. It reaches MCP servers from it with the
# commands its first message names, so the model calls IRODA through bash.
SHELL_TOOLS = {"freehand": {"bash"}}
# Grok Build offers MCP tools only through these two meta-tools. The model finds a
# tool with `search_tool`, then calls it with `use_tool` by its `<server>__<tool>` key.
META_TOOLS = {"grok-build": {"search_tool", "use_tool"}}
# How each CLI names the tools of the `iroda` MCP server.
PREFIXES = ("mcp__iroda__", "mcp_iroda_", "iroda__", "iroda_", "")


def iroda_tool_names(directory) -> set[str]:
    """All IRODA tool names, read from a writable copy of the seed."""
    database = directory / "names.db"
    shutil.copyfile(SEED, database)
    tools = asyncio.run(make_server(Iroda(database, True)).list_tools())
    return {tool.name for tool in tools}


def iroda_name(name: str, names: set[str]) -> str | None:
    for prefix in PREFIXES:
        if name.startswith(prefix) and name.removeprefix(prefix) in names:
            return name.removeprefix(prefix)
    return None


def test_internal_tools_cover_each_harness():
    assert set(INTERNAL_TOOLS) == set(BUNDLED_HARNESSES)


@pytest.mark.parametrize("harness", BUNDLED_HARNESSES)
def test_bundled_harness_setup(harness):
    assert default_command(harness) == BUNDLED_COMMAND
    compose = harness_compose(harness)
    assert compose == ROOT / "harnesses" / harness / "compose.yaml"
    service = yaml.safe_load(compose.read_text())["services"]["default"]
    assert service["network_mode"] == "none"
    assert service["build"]["target"] == harness
    dockerfile = (ROOT / "harnesses" / "Dockerfile").read_text()
    assert re.search(rf"^FROM base AS {re.escape(harness)}$", dockerfile, re.MULTILINE)
    assert f"ENV IRODA_HARNESS={harness}\n" in dockerfile
    wrapper = (ROOT / "harnesses" / "run.mjs").read_text()
    assert re.search(rf'^  async "?{re.escape(harness)}"?\(', wrapper, re.MULTILINE)


def test_other_names_use_the_reference_agent():
    assert default_command("my-agent") == REFERENCE_COMMAND
    assert harness_compose("my-agent") == ROOT / "environment" / "compose.yaml"


@pytest.mark.parametrize("harness", sorted(BRIDGE_SDKS))
def test_bridge_sdk_is_required(monkeypatch, harness):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    with pytest.raises(ValueError, match="--extra providers"):
        make_task(BUNDLED_COMMAND, harness)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_wrapper_parses():
    subprocess.run(["node", "--check", str(ROOT / "harnesses" / "run.mjs")], check=True)


def test_mcp_config_uses_the_ipv4_loopback():
    from types import SimpleNamespace

    from inspect_ai.tool import MCPServerConfigHTTP

    config = MCPServerConfigHTTP(
        name="iroda",
        type="http",
        url="http://localhost:13131/mcp/iroda",
        headers={"a": "b"},
    )
    loaded = json.loads(mcp_config(SimpleNamespace(mcp_server_configs=[config])))
    assert loaded["url"] == "http://127.0.0.1:13131/mcp/iroda"
    assert loaded["headers"] == {"a": "b"}


def test_plain_text_joins_text_parts():
    @tool
    def lookup():
        async def execute(code: str):
            """Look up a code.

            Args:
                code: The code.
            """
            return [ContentText(text='{"a": 1}'), ContentText(text=code)]

        return execute

    wrapped = plain_text(lookup())
    assert asyncio.run(wrapped(code="x")) == '{"a": 1}\nx'
    original, copy = ToolDef(lookup()), ToolDef(wrapped)
    assert (copy.name, copy.description) == (original.name, original.description)
    assert copy.parameters == original.parameters


@pytest.mark.harness
@pytest.mark.parametrize("case", load_tasks(DATASET), ids=lambda case: case.id)
@pytest.mark.parametrize("harness", BUNDLED_HARNESSES)
def test_harness_roundtrip(tmp_path, monkeypatch, harness, case):
    monkeypatch.setattr(
        "iroda_bench.runner.mkdtemp", lambda **kwargs: mkdtemp(dir=tmp_path, **kwargs)
    )
    names = iroda_tool_names(tmp_path)
    requests = []

    if case.kind == "answer":
        tool_name, args = "irodai_kornyezet", {}
        completion = json.dumps(case.expected)
        expected_in_result = case.expected["fordulonap"]
    else:
        tool_name = "feladat_letrehozas"
        args = case.expected.model_dump(exclude={"ajanlat_id"})
        args["ugy"] = {"tipus": "ajánlat", "azonosito": case.expected.ajanlat_id}
        completion = "Létrehoztam a feladatot."
        expected_in_result = "hatarido"

    def respond(messages, tools, tool_choice, config):
        offered = {tool.name: iroda_name(tool.name, names) for tool in tools}
        requests.append(offered)
        results = [message for message in messages if message.role == "tool"]
        last = results[-1] if results else None
        if harness in SHELL_TOOLS and tools:
            return shell_step(messages, results)
        side_call = harness in META_TOOLS and not META_TOOLS[harness] <= set(offered)
        # A meta-tool harness first finds the tool, then calls it by catalog key.
        if tools and not side_call and harness in META_TOOLS and last is None:
            call = ToolCall(
                id="call_0", function="search_tool", arguments={"query": tool_name}
            )
        elif tools and last is not None and last.function == "search_tool":
            assert f"iroda__{tool_name}" in last.text
            call = ToolCall(
                id="call_1",
                function="use_tool",
                arguments={"tool_name": f"iroda__{tool_name}", "tool_input": args},
            )
        # Requests without tools are the CLI's own side calls, such as titles.
        elif last is not None or not tools or side_call:
            if last is not None:
                assert expected_in_result in last.text
                assert not last.text.lstrip().startswith("[")
            return ModelOutput.from_content("model", completion)
        else:
            name = next(full for full, short in offered.items() if short == tool_name)
            call = ToolCall(id="call_1", function=name, arguments=args)
        message = ChatMessageAssistant(content="", tool_calls=[call])
        return ModelOutput(
            model="model",
            choices=[ChatCompletionChoice(message=message, stop_reason="tool_calls")],
        )

    def shell_step(messages, results):
        # Freehand names the servers and its `mcp` commands in the first message.
        first = next(message.text for message in messages if message.role == "user")
        note = re.search(r"<mcp_servers>(.*?)</mcp_servers>", first, re.DOTALL)
        assert note and "\n- iroda" in note.group(1)
        mcp = re.search(r"`(.+?) tools <server>`", note.group(1)).group(1)
        if not results:
            command = f"{mcp} tools iroda"
        elif len(results) == 1:
            # The live tool list follows the case kind, as in every other harness.
            listed = results[0].text
            assert ("feladat_letrehozas" in listed) == (case.kind == "task_insert")
            assert "irodai_kornyezet" in listed
            arguments = shlex.quote(json.dumps(args, ensure_ascii=False))
            command = f"{mcp} call iroda {tool_name} {arguments}"
        else:
            assert expected_in_result in results[-1].text
            return ModelOutput.from_content("model", completion)
        call = ToolCall(
            id=f"call_{len(results)}", function="bash", arguments={"command": command}
        )
        message = ChatMessageAssistant(content="", tool_calls=[call])
        return ModelOutput(
            model="model",
            choices=[ChatCompletionChoice(message=message, stop_reason="tool_calls")],
        )

    log = eval(
        make_task(BUNDLED_COMMAND, harness),
        model=get_model("mockllm/model", custom_outputs=respond, memoize=False),
        sample_id=case.id,
        display="none",
        log_dir=str(tmp_path / "logs"),
        debug_errors=True,
    )[0]
    assert log.status == "success"
    sample = log.samples[0]
    assert sample.scores["office_score"].value == "C"
    assert sample.metadata["agent"]["returncode"] == 0

    with_tools = [offered for offered in requests if offered]
    assert with_tools
    for offered in with_tools:
        extra = {full for full, short in offered.items() if short is None}
        allowed = META_TOOLS.get(harness, set()) | SHELL_TOOLS.get(harness, set())
        assert extra <= INTERNAL_TOOLS[harness] | allowed
        if harness in META_TOOLS or harness in SHELL_TOOLS:
            # The tool results checked in `respond` show the calls went through.
            continue
        visible = {short for short in offered.values() if short is not None}
        assert ("feladat_letrehozas" in visible) == (case.kind == "task_insert")
        assert "irodai_kornyezet" in visible

    image = sample.metadata["agent"]["image"]
    assert image["network_mode"] == "none"
    assert (
        image["labels"]["org.opencontainers.image.title"] == f"iroda-harness-{harness}"
    )
    assert log.eval.metadata["harness"] == harness
    assert log.eval.metadata["command"] == BUNDLED_COMMAND


def test_bundled_harnesses_match_their_folders():
    folders = {
        path.parent.name
        for path in (ROOT / "harnesses").glob("*/compose.yaml")
        if path.parent.name != "local"
    }
    assert folders == set(BUNDLED_HARNESSES)


def test_freehand_requirements_pin_the_built_version():
    dockerfile = (ROOT / "harnesses" / "Dockerfile").read_text()
    version = re.search(r"^ARG FREEHAND_VERSION=(\S+)$", dockerfile, re.MULTILINE)[1]
    requirements = (ROOT / "harnesses" / "freehand" / "requirements.txt").read_text()
    pins = re.findall(r"^([\w.-]+)==(\S+)$", requirements, re.MULTILINE)
    assert ("freehand-ai", version) in pins
    assert all(
        not line or line.startswith("#") or "==" in line
        for line in requirements.splitlines()
    )


@pytest.mark.parametrize("guide", ["docs/agent.en.md", "docs/agent.hu.md"])
def test_guides_list_the_pinned_versions(guide):
    dockerfile = (ROOT / "harnesses" / "Dockerfile").read_text()
    pinned = re.findall(r'npm install --global "(@?[\w./-]+)@\$\{(\w+)\}"', dockerfile)
    # Python CLIs are pinned as `"package==${VERSION}"` in the install and the label.
    pinned += sorted(set(re.findall(r'"([\w.-]+)==\$\{(\w+)\}"', dockerfile)))
    versions = dict(re.findall(r"^ARG (\w+_VERSION)=(\S+)$", dockerfile, re.MULTILINE))
    text = (ROOT / guide).read_text()
    assert len(pinned) == len(BUNDLED_HARNESSES)
    for package, arg in pinned:
        assert f"`{package}` {versions[arg]}" in text, package
