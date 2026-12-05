import json
from pathlib import Path
from tempfile import mkdtemp

import anyio
import pytest
from inspect_ai import eval
from inspect_ai.log import read_eval_log, write_eval_log
from inspect_ai.model import ModelAPI, ModelOutput, ModelUsage, modelapi

from iroda_bench import retry as retry_module
from iroda_bench.retry import main, retry
from iroda_bench.runner import DATASET, ROOT
from iroda_bench.scoring import load_tasks

CASES = {case.id: case for case in load_tasks(DATASET)}
TASK = str(ROOT / "benchmark.py") + "@model_benchmark"
# How the scripted model treats the date case: "fail", "slow" or "answer".
BEHAVIOR = {"office-date": "answer"}


@modelapi(name="iroda-retry-test")
def scripted_api():
    class Scripted(ModelAPI):
        async def generate(self, input, tools, tool_choice, config):
            prompt = input[-1].text
            if prompt != CASES["office-date"].prompt:
                text = "Nem tudom."
            elif BEHAVIOR["office-date"] == "fail":
                raise RuntimeError("provider unavailable")
            elif BEHAVIOR["office-date"] == "slow":
                await anyio.sleep(3)
                text = "{}"
            else:
                text = json.dumps(CASES["office-date"].expected)
            return ModelOutput.from_content(
                "scripted",
                text,
            ).model_copy(update={"usage": ModelUsage(input_tokens=1, output_tokens=1)})

    return Scripted


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "iroda_bench.runner.mkdtemp", lambda **kwargs: mkdtemp(dir=tmp_path, **kwargs)
    )

    def first_run(behavior, **options):
        BEHAVIOR["office-date"] = behavior
        log = eval(
            TASK,
            model="iroda-retry-test/scripted",
            display="none",
            log_dir=str(tmp_path / "logs"),
            **options,
        )[0]
        BEHAVIOR["office-date"] = "answer"
        return log

    return first_run


def results(log):
    return {
        sample.id: sample.scores["office_score"].value if sample.scores else "error"
        for sample in log.samples
    }


def test_retry_reruns_only_errored_trials(run):
    first = run("fail", fail_on_error=False)
    assert first.status == "success"
    assert results(first) == {"office-date": "error", "quote-follow-up": "I"}
    original = Path(first.location).read_bytes()

    retried = retry(Path(first.location), allow_source_change=True)

    assert retried.status == "success"
    assert Path(retried.location).parent == Path(first.location).parent
    assert Path(first.location).read_bytes() == original
    assert results(retried) == {"office-date": "C", "quote-follow-up": "I"}
    kept = {sample.id: sample.uuid for sample in first.samples}
    assert (
        next(s for s in retried.samples if s.id == "quote-follow-up").uuid
        == kept["quote-follow-up"]
    )
    stored = read_eval_log(retried.location, header_only=True)
    info = stored.metadata["retry"]
    assert info["from_log"] == Path(first.location).name
    assert [(t["id"], t["epoch"]) for t in info["trials"]] == [("office-date", 1)]
    assert info["trials"][0]["reason"].startswith("error: RuntimeError")
    assert stored.metadata["harness"] == "iroda-loop"
    assert retry(Path(retried.location), allow_source_change=True) is None


def test_retry_runs_trials_an_aborted_run_never_started(run):
    first = run("fail", max_samples=1)
    assert first.status == "error"
    assert "I" not in results(first).values()

    retried = retry(Path(first.location), allow_source_change=True)

    assert retried.status == "success"
    assert results(retried) == {"office-date": "C", "quote-follow-up": "I"}


def test_time_limit_trials_rerun_only_on_request(run):
    first = run("slow", time_limit=1, fail_on_error=False)
    assert first.status == "success"
    assert results(first) == {"office-date": "I", "quote-follow-up": "I"}
    assert retry(Path(first.location), allow_source_change=True) is None

    retried = retry(Path(first.location), time_limit=True, allow_source_change=True)

    assert results(retried) == {"office-date": "C", "quote-follow-up": "I"}
    trials = read_eval_log(retried.location, header_only=True).metadata["retry"]
    assert trials["trials"][0]["reason"] == "time limit (1)"


def test_retry_refuses_changed_inputs_and_code(run, monkeypatch, capsys):
    first = run("fail", fail_on_error=False)
    first.eval.metadata["source"] = {"commit": "a" * 40, "dirty": False}
    write_eval_log(first)
    for checkout in (
        {"commit": "b" * 40, "dirty": False},
        {"commit": "a" * 40, "dirty": True},
    ):
        monkeypatch.setattr(
            retry_module, "source_info", lambda root, checkout=checkout: checkout
        )
        with pytest.raises(ValueError, match="Check out the logged commit"):
            retry(Path(first.location))
    monkeypatch.setattr(
        retry_module, "source_info", lambda root: {"commit": "a" * 40, "dirty": False}
    )
    assert retry(Path(first.location)).status == "success"

    first.eval.metadata["tasks_sha256"] = "0" * 64
    write_eval_log(first)
    assert main([first.location, "--allow-source-change"]) == 2
    assert "tasks.jsonl differs" in capsys.readouterr().err
