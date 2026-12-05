"""Re-run only the trials of a benchmark log that did not finish.

A trial that raised an error (provider failure, request timeout, agent crash
or agent timeout) has no score, and a trial the run never reached has no
record at all. Both are re-run. Scored trials are kept as they are, so a
correct or incorrect answer is never retried. A trial stopped by the time
limit was scored as incorrect; it is re-run only with `--time-limit`, because
a slow model and a stalled provider look the same in the log.

The retry runs with the configuration recorded in the log and writes a new
log next to it. The original log is left unchanged. The new log's metadata
lists the re-run trials and the checkout and host that ran them.
"""

import argparse
import hashlib
import sys
from pathlib import Path

from inspect_ai import eval_retry
from inspect_ai.log import (
    EvalLog,
    MetadataEdit,
    ProvenanceData,
    edit_eval_log,
    invalidate_samples,
    read_eval_log,
    recover_eval_log,
    write_eval_log,
)

from iroda import SEED
from iroda_bench.provenance import host_info, source_info
from iroda_bench.runner import DATASET, ROOT

TASKS = ("model_benchmark", "agent_benchmark")
TIME_LIMITS = ("time", "working")


def check_source(log: EvalLog, allow_source_change: bool) -> None:
    """Refuse a retry that would mix trials of different inputs or code."""
    metadata = log.eval.metadata or {}
    name = log.eval.task_registry_name or log.eval.task
    if Path(log.eval.task_file or "").name != "benchmark.py" or name not in TASKS:
        raise ValueError(f"Not an IRODA benchmark log: task {name!r}.")
    for key, path in (("seed_sha256", SEED), ("tasks_sha256", DATASET)):
        if metadata.get(key) != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError(
                f"{path.name} differs from the one in the log ({key}). "
                "The retried trials would use different inputs."
            )
    if allow_source_change:
        return
    before, now = metadata.get("source", {}), source_info(ROOT)
    if "commit" not in before or "commit" not in now:
        raise ValueError(
            "Cannot compare the benchmark checkout with the log. "
            "Pass --allow-source-change to retry anyway."
        )
    if before["commit"] != now["commit"] or before["dirty"] or now["dirty"]:
        raise ValueError(
            f"The log was run at commit {before['commit']}"
            f"{' with uncommitted changes' if before['dirty'] else ''}; the checkout "
            f"is at {now['commit']}{' with uncommitted changes' if now['dirty'] else ''}. "
            "Check out the logged commit, or pass --allow-source-change."
        )


def plan(log: EvalLog, time_limit: bool) -> tuple[list[dict], list[str]]:
    """The finished trials to re-run, and the UUIDs of scored ones among them."""
    rerun, invalidate = [], []
    for sample in log.samples or []:
        if sample.error is not None:
            reason = f"error: {sample.error.message.splitlines()[0][:200]}"
        elif time_limit and sample.limit and sample.limit.type in TIME_LIMITS:
            reason = f"{sample.limit.type} limit ({sample.limit.limit:g})"
            invalidate.append(sample.uuid)
        else:
            continue
        rerun.append({"id": sample.id, "epoch": sample.epoch, "reason": reason})
    return rerun, invalidate


def retry(
    path: Path,
    *,
    time_limit: bool = False,
    allow_source_change: bool = False,
    **options,
) -> EvalLog | None:
    """Re-run the unfinished trials of a log. Returns None if none remain."""
    log = read_eval_log(str(path))
    recovered = None
    if log.status == "started":
        # The process died without closing the log. Recover the trials that
        # finished; Inspect keeps the others in a buffer next to the log.
        log = recovered = recover_eval_log(str(path), cleanup=False, trust_log=True)
    check_source(log, allow_source_change)

    rerun, invalidate = plan(log, time_limit)
    unfinished = log.status != "success"
    for trial in rerun:
        print(f"Re-run {trial['id']} (epoch {trial['epoch']}): {trial['reason']}")
    if unfinished:
        print(f"The run ended with status {log.status!r}; unstarted trials also run.")
    if not rerun and not unfinished:
        print("Every trial finished. Nothing to retry.")
        return None

    if invalidate:
        log = invalidate_samples(
            log,
            invalidate,
            ProvenanceData(author="iroda_bench.retry", reason="Time limit retry"),
        )
    retried = eval_retry(log, log_dir=str(path.parent), **options)[0]

    retried = edit_eval_log(
        retried,
        [
            MetadataEdit(
                metadata_set={
                    "retry": {
                        "from_log": path.name,
                        "from_status": log.status,
                        "trials": rerun,
                        "time_limit": time_limit,
                        "source": source_info(ROOT),
                        "host": host_info(),
                    }
                }
            )
        ],
        ProvenanceData(author="iroda_bench.retry", reason="Retry of unfinished trials"),
    )
    write_eval_log(retried)
    if recovered is not None and retried.status == "success" and recovered.location:
        Path(recovered.location).unlink(missing_ok=True)
    print(f"Wrote {retried.location} with status {retried.status!r}.")
    return retried


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m iroda_bench.retry",
        description="Re-run the trials of an IRODA log that errored or never ran.",
    )
    parser.add_argument("log", type=Path, help="the .eval log to continue")
    parser.add_argument(
        "--time-limit",
        action="store_true",
        help="also re-run trials stopped by the time limit",
    )
    parser.add_argument(
        "--allow-source-change",
        action="store_true",
        help="retry even if the checkout differs from the logged commit",
    )
    parser.add_argument("--max-samples", type=int, help="trials to run in parallel")
    parser.add_argument(
        "--retry-on-error",
        type=int,
        help="times to retry a trial that errors again during this run",
    )
    parser.add_argument("--display", help="Inspect display type, such as plain")
    args = parser.parse_args(argv)
    options = {
        key: value
        for key in ("max_samples", "retry_on_error", "display")
        if (value := getattr(args, key)) is not None
    }
    try:
        retried = retry(
            args.log,
            time_limit=args.time_limit,
            allow_source_change=args.allow_source_change,
            **options,
        )
    except (ValueError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0 if retried is None or retried.status == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
