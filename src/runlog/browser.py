from dataclasses import asdict
from pathlib import Path

import reacton
import reacton.ipywidgets as w
import yaml

from runlog.core import list_runs, load_metadata, load_run


def _format_run(log_dir: Path, run_name: str, index: int) -> str:
    try:
        meta_yaml = yaml.safe_dump(asdict(load_metadata(log_dir, run_name)), sort_keys=False)
    except FileNotFoundError as e:
        meta_yaml = f"(no metadata: {e})"
    try:
        cfg, _ = load_run(log_dir, run_name)
        cfg_yaml = yaml.safe_dump(cfg, sort_keys=False)
    except FileNotFoundError as e:
        cfg_yaml = f"(no config: {e})"
    return f"index: {index}\n\n# metadata\n{meta_yaml}\n# config\n{cfg_yaml}"


@reacton.component
def RunBrowser(log_dir: Path):
    runs = list_runs(log_dir)
    initial = runs[0] if runs else None
    selected, set_selected = reacton.use_state(initial)

    with w.VBox() as main:
        if not runs:
            w.Label(value=f"No runs found in {log_dir}")
        else:
            assert selected is not None
            options = [(f"[{i}] {name}", name) for i, name in enumerate(runs)]
            w.Dropdown(options=options, value=selected, on_value=set_selected)
            details = _format_run(log_dir, selected, runs.index(selected))
            w.HTML(value=f"<pre>{details}</pre>")
    return main
