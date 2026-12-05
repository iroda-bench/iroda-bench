import json
from tempfile import mkdtemp

import pytest
from inspect_ai import eval
from inspect_ai.model import (
    ChatCompletionChoice,
    ChatMessageAssistant,
    ModelOutput,
    get_model,
)
from inspect_ai.tool import ToolCall

from iroda import SEED
from iroda_bench.provenance import MODEL_HARNESS, check_harness
from iroda_bench.runner import DATASET, make_task
from iroda_bench.scoring import load_tasks


@pytest.mark.parametrize(
    "mode", ["model", pytest.param("agent", marks=pytest.mark.docker)]
)
@pytest.mark.parametrize("case", load_tasks(DATASET), ids=lambda case: case.id)
def test_benchmark_roundtrip(tmp_path, monkeypatch, mode, case):
    monkeypatch.setattr(
        "iroda_bench.runner.mkdtemp", lambda **kwargs: mkdtemp(dir=tmp_path, **kwargs)
    )
    seed_bytes = SEED.read_bytes()
    called = []

    def respond(messages, tools, tool_choice, config):
        if messages[-1].role == "tool":
            assert expected_in_result in messages[-1].text
            called.append(tool_name)
            return ModelOutput.from_content("model", completion)
        name = next(tool.name for tool in tools if tool.name.endswith(tool_name))
        assert any(tool.name.endswith("feladat_letrehozas") for tool in tools) == (
            case.kind == "task_insert"
        )
        message = ChatMessageAssistant(
            content="",
            tool_calls=[ToolCall(id="call_1", function=name, arguments=args)],
        )
        return ModelOutput(
            model="model",
            choices=[ChatCompletionChoice(message=message, stop_reason="tool_calls")],
        )

    if case.kind == "answer":
        tool_name = "irodai_kornyezet"
        args = {}
        completion = json.dumps(case.expected)
        expected_in_result = case.expected["fordulonap"]
    else:
        tool_name = "feladat_letrehozas"
        args = case.expected.model_dump(exclude={"ajanlat_id"})
        args["ugy"] = {"tipus": "ajánlat", "azonosito": case.expected.ajanlat_id}
        completion = "Létrehoztam a feladatot."
        expected_in_result = "hatarido"

    model = get_model("mockllm/model", custom_outputs=respond, memoize=False)
    command = "python /app/example_agent.py" if mode == "agent" else None
    epochs = 2 if mode == "model" and case.kind == "task_insert" else 1
    log = eval(
        make_task(command),
        model=model,
        sample_id=case.id,
        epochs=epochs,
        max_samples=2,
        display="none",
        log_dir=str(tmp_path / "logs"),
        debug_errors=True,
    )[0]
    assert log.status == "success"
    assert called == [tool_name] * epochs
    assert [sample.scores["office_score"].value for sample in log.samples] == [
        "C"
    ] * epochs
    assert SEED.read_bytes() == seed_bytes
    assert not list(tmp_path.glob("iroda-*"))

    metadata = log.eval.metadata
    assert metadata["mode"] == mode
    assert metadata["harness"] == ("reference" if mode == "agent" else MODEL_HARNESS)
    assert set(metadata["host"]) >= {"platform", "python", "sqlite"}
    assert "commit" in metadata["source"] or "error" in metadata["source"]
    if mode == "model":
        assert "command" not in metadata
        assert all("agent" not in sample.metadata for sample in log.samples)
        return
    assert metadata["command"] == command
    assert metadata["docker"]["server"]
    for sample in log.samples:
        agent = sample.metadata["agent"]
        assert agent["returncode"] == 0
        assert agent["stderr_truncated"] is False
        assert agent["image"]["id"].startswith("sha256:")
        assert agent["image"]["network_mode"] == "none"


@pytest.mark.parametrize("name", ["reference", "my-agent", "v2.1_test", "A" * 64])
def test_harness_names_accepted(name):
    assert check_harness(name) == name
    assert make_task("python /app/x.py", name).metadata["harness"] == name


@pytest.mark.parametrize(
    "name", ["", "../x", "a/b", "-x", ".x", "a b", "A" * 65, MODEL_HARNESS]
)
def test_harness_names_rejected(name):
    with pytest.raises(ValueError, match="Harness name"):
        make_task("python /app/x.py", name)


def test_model_mode_keeps_fixed_harness():
    assert make_task().metadata["harness"] == MODEL_HARNESS
    with pytest.raises(ValueError, match="fixed IRODA loop"):
        make_task(None, "reference")


def test_dataset_rejects_duplicate_ids(tmp_path):
    first = DATASET.read_text(encoding="utf-8").splitlines()[0]
    path = tmp_path / "tasks.jsonl"
    path.write_text(f"{first}\n{first}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unique IDs"):
        load_tasks(path)


@pytest.mark.parametrize(
    ("model", "env"),
    [
        ("openrouter/qwen/qwen3-235b-a22b-2507", {"OPENROUTER_API_KEY": "x"}),
        ("hf-inference-providers/openai/gpt-oss-120b", {"HF_TOKEN": "x"}),
        (
            "openai/azure/gpt-4.1-mini",
            {
                "AZURE_OPENAI_API_KEY": "x",
                "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com",
            },
        ),
        (
            "bedrock/eu.amazon.nova-pro-v1:0",
            {
                "AWS_REGION": "eu-central-1",
                "AWS_ACCESS_KEY_ID": "x",
                "AWS_SECRET_ACCESS_KEY": "x",
            },
        ),
    ],
)
@pytest.mark.providers
def test_default_install_resolves_hosted_providers(monkeypatch, model, env):
    # These providers must work without `--extra providers`. No request is sent.
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert get_model(model).name == model.split("/", 1)[1]


@pytest.mark.parametrize(
    ("model", "sdk", "env"),
    [
        (
            "azureai/Mistral-Large-2411",
            "azure.ai.inference",
            {
                "AZUREAI_API_KEY": "x",
                "AZUREAI_BASE_URL": "https://example.services.ai.azure.com/models",
            },
        ),
        ("mistral/mistral-large-latest", "mistralai", {"MISTRAL_API_KEY": "x"}),
        ("grok/grok-4", "xai_sdk", {"XAI_API_KEY": "x"}),
    ],
)
@pytest.mark.providers
def test_providers_extra_resolves_hosted_providers(monkeypatch, model, sdk, env):
    # Run with `uv run --locked --extra providers`. No request is sent.
    pytest.importorskip(sdk)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert get_model(model).name == model.split("/", 1)[1]
