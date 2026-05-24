from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
import os
import socket
import subprocess

import yaml

TIMESTAMP_FORMAT = "%Y-%m-%d_%H-%M-%S"
CONFIG_FILENAME = "config.yaml"
RUN_METADATA_FILENAME = "run.yaml"


@dataclass(frozen=True)
class GitState:
    commit: str | None
    dirty: bool | None


@dataclass(frozen=True)
class RunMetadata:
    run_name: str
    timestamp: str
    git_commit: str | None
    git_dirty: bool | None
    hostname: str
    slurm_job_id: str | None


def _git_state(repo: Path) -> GitState:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        return GitState(commit=commit, dirty=bool(status.strip()))
    except (subprocess.CalledProcessError, FileNotFoundError):
        return GitState(commit=None, dirty=None)


def _metadata_path(log_dir: Path, run_name: str) -> Path:
    return log_dir / run_name / "metadata" / RUN_METADATA_FILENAME


def _config_path(log_dir: Path, run_name: str) -> Path:
    return log_dir / run_name / "metadata" / CONFIG_FILENAME


def _output_path(log_dir: Path, run_name: str) -> Path:
    return log_dir / run_name / "output"


def start_run(log_dir: Path, cfg: Any, run_name: str | None = None) -> Path:
    timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)
    name = run_name if run_name is not None else timestamp

    run_dir = log_dir / name
    output_dir = run_dir / "output"
    metadata_dir = run_dir / "metadata"
    output_dir.mkdir(parents=True, exist_ok=False)
    metadata_dir.mkdir(parents=True, exist_ok=False)

    with (metadata_dir / CONFIG_FILENAME).open("w") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)

    git = _git_state(Path.cwd())
    metadata = RunMetadata(
        run_name=name,
        timestamp=timestamp,
        git_commit=git.commit,
        git_dirty=git.dirty,
        hostname=socket.gethostname(),
        slurm_job_id=os.environ.get("SLURM_JOB_ID"),
    )
    with (metadata_dir / RUN_METADATA_FILENAME).open("w") as f:
        yaml.safe_dump(asdict(metadata), f, sort_keys=False)

    return output_dir


def load_run(log_dir: Path, run_name: str) -> tuple[Any, Path]:
    cfg_path = _config_path(log_dir, run_name)
    output_dir = _output_path(log_dir, run_name)
    if not cfg_path.exists() or not output_dir.exists():
        raise FileNotFoundError(
            f"Run {run_name!r} not found under {log_dir} (expected {cfg_path})"
        )
    with cfg_path.open() as f:
        cfg = yaml.safe_load(f)
    return cfg, output_dir


def list_runs(log_dir: Path) -> list[str]:
    if not log_dir.exists():
        return []
    return sorted(
        (p.name for p in log_dir.iterdir() if p.is_dir()),
        reverse=True,
    )


def load_metadata(log_dir: Path, run_name: str) -> RunMetadata:
    path = _metadata_path(log_dir, run_name)
    if not path.exists():
        raise FileNotFoundError(f"Metadata for run {run_name!r} not found at {path}")
    with path.open() as f:
        return RunMetadata(**yaml.safe_load(f))
