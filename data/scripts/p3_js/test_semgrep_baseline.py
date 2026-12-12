import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd


SCRIPT = Path(__file__).with_name("run_semgrep_baseline.py")
SPEC = importlib.util.spec_from_file_location("run_semgrep_baseline", SCRIPT)
baseline = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(baseline)


def test_metrics_are_reported_separately_for_val_test_and_language():
    frame = pd.DataFrame(
        [
            {"language": "javascript", "label": 1, "split": "val"},
            {"language": "typescript", "label": 0, "split": "val"},
            {"language": "javascript", "label": 1, "split": "test"},
            {"language": "typescript", "label": 0, "split": "test"},
        ]
    )
    report = baseline._metrics_by_split(frame, levels=np.array([3, 0, 3, 0]))
    assert set(report) == {"val", "test"}
    assert set(report["test"]["by_language"]) == {"javascript", "typescript"}
    assert report["test"]["by_language"]["javascript"]["level_3"]["recall"] == 1.0
