"""Describe the host, the source checkout and the agent image for run logs.

Every lookup is best effort. A missing tool or a failed command is recorded as
an error string, never raised, so provenance can't fail a trial.
"""

import json
import platform
import re
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

from inspect_ai.util import SandboxEnvironment
from inspect_ai.util import subprocess as async_subprocess
from inspect_ai.util._sandbox.docker.docker import DockerSandboxEnvironment

MODEL_HARNESS = "iroda-loop"
HARNESS_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def check_harness(name: str) -> str:
    """Return a harness name that is safe to use as one log folder."""
    if not HARNESS_NAME.fullmatch(name) or name == MODEL_HARNESS:
        raise ValueError(
            "Harness name must be 1-64 letters, digits, '.', '_' or '-', start with "
            f"a letter or digit, and differ from {MODEL_HARNESS!r}: {name!r}"
        )
    return name


def _run(argv: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(
        argv, cwd=cwd, capture_output=True, text=True, timeout=20, check=True
    )
    return result.stdout.strip()


def host_info() -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
    }


def source_info(root: Path) -> dict[str, Any]:
    """Commit and uncommitted changes of the benchmark checkout."""
    try:
        commit = _run(["git", "rev-parse", "HEAD"], root)
        changed = _run(["git", "status", "--porcelain"], root)
    except (OSError, subprocess.SubprocessError) as error:
        return {"error": str(error)}
    return {"commit": commit, "dirty": bool(changed)}


def docker_info() -> dict[str, Any]:
    try:
        versions = json.loads(_run(["docker", "version", "--format", "json"]))
        compose = _run(["docker", "compose", "version", "--short"])
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {"error": str(error)}
    server = versions.get("Server") or {}
    return {
        "client": (versions.get("Client") or {}).get("Version"),
        "server": server.get("Version"),
        "server_os": server.get("Os"),
        "server_arch": server.get("Arch"),
        "compose": compose,
    }


async def _docker_json(*args: str) -> Any:
    result = await async_subprocess(["docker", *args], timeout=20)
    if not result.success:
        raise RuntimeError(result.stderr.strip() or f"docker {args[0]} failed")
    return json.loads(result.stdout)


async def image_info(environment: SandboxEnvironment) -> dict[str, Any]:
    """Identify the image behind a Docker sandbox container.

    The image ID changes with every rebuild, so it tells two builds apart even
    when they share a tag. OCI labels such as org.opencontainers.image.revision
    carry the agent's own source revision when the build sets them.
    """
    try:
        docker = environment.as_type(DockerSandboxEnvironment)
        # Inspect keeps the Compose project and service names private.
        project, service = docker._project.name, docker._service
    except (TypeError, AttributeError):
        return {"error": "The sandbox is not a Docker sandbox."}
    try:
        listed = await async_subprocess(
            [
                "docker",
                "ps",
                "--quiet",
                "--no-trunc",
                "--filter",
                f"label=com.docker.compose.project={project}",
                "--filter",
                f"label=com.docker.compose.service={service}",
            ],
            timeout=20,
        )
        container = (await _docker_json("inspect", listed.stdout.split()[0]))[0]
        image = (await _docker_json("image", "inspect", container["Image"]))[0]
    except (OSError, RuntimeError, ValueError, IndexError, KeyError) as error:
        return {"error": str(error) or type(error).__name__}
    config = image.get("Config") or {}
    return {
        "name": (container.get("Config") or {}).get("Image"),
        "id": image.get("Id"),
        "repo_tags": image.get("RepoTags") or [],
        "repo_digests": image.get("RepoDigests") or [],
        "created": image.get("Created"),
        "architecture": image.get("Architecture"),
        "labels": config.get("Labels") or {},
        "network_mode": (container.get("HostConfig") or {}).get("NetworkMode"),
    }
