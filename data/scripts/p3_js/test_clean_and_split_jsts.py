import importlib.util
import json
from pathlib import Path

import pandas as pd


SCRIPT = Path(__file__).with_name("clean_and_split_jsts.py")
SPEC = importlib.util.spec_from_file_location("clean_and_split_jsts", SCRIPT)
pipeline = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(pipeline)


def test_cleaning_filters_minified_and_conflicting_rows_before_split():
    frame = pd.DataFrame(
        [
            {"id": "safe", "language": "js", "code": "function safe() {\n  return true;\n}", "label": 0, "project": "a"},
            {"id": "vuln", "language": "javascript", "code": "function unsafe() {\n  return input;\n}", "label": 1, "project": "b"},
            {"id": "min", "language": "javascript", "code": "x" * 1200, "label": 0, "project": "c"},
            {"id": "conflict-a", "language": "typescript", "code": "function same() { return 1; }", "label": 0, "project": "d"},
            {"id": "conflict-b", "language": "typescript", "code": "function same() { return 1; }", "label": 1, "project": "e"},
        ]
    )
    cleaned, stats = pipeline.clean_and_deduplicate(frame)
    assert set(cleaned["id"]) == {"safe", "vuln"}
    assert stats["dropped_minified"] == 1
    assert stats["dropped_conflicting_label_rows"] == 2


def test_split_keeps_project_and_commit_pairs_together_and_schema_is_exact():
    rows = []
    for index in range(6):
        rows.append(
            {
                "language": "javascript" if index % 2 == 0 else "typescript",
                "code": f"function f{index}() {{\n  return {index};\n}}",
                "label": index % 2,
                "project": f"project-{index}",
                "commit_hash": f"commit-{index // 2}",
                "cwe": "CWE-79",
                "cve_id": f"CVE-2024-{index:04d}",
                "commit_date": "2024-01-02T00:00:00Z",
            }
        )
    split = pipeline.split_by_project(pd.DataFrame(rows))
    assert (split.groupby("commit_hash")["split"].nunique() == 1).all()
    output = pipeline.format_standard_schema(split)
    assert list(output.columns) == pipeline.EXPECTED_COLUMNS
    assert set(output["split"]) == {"train", "val", "test"}
    assert set(output.loc[output.label == 0, "cwe"]) == {"NONE"}
    assert output["id"].str.match(r"^(javascript|typescript)_cvefixes_\d{6}$").all()


def test_full_pipeline_writes_parquet_and_token_statistics(tmp_path, monkeypatch):
    rows = []
    for index in range(6):
        rows.append(
            {
                "language": "javascript" if index % 2 == 0 else "typescript",
                "code": f"function f{index}() {{\n  return {index};\n}}",
                "label": index % 2,
                "project": f"project-{index}",
                "commit_hash": f"commit-{index // 2}",
                "cwe": "CWE-79",
                "cve_id": "",
                "commit_date": "2024-01-02",
            }
        )
    raw_path = tmp_path / "input.parquet"
    output_path = tmp_path / "processed" / "jsts.parquet"
    stats_path = tmp_path / "processed" / "stats.json"
    pd.DataFrame(rows).to_parquet(raw_path)

    class FakeTokenizer:
        @staticmethod
        def encode(code, **_kwargs):
            return code.split()

    monkeypatch.setattr(pipeline.AutoTokenizer, "from_pretrained", lambda _name: FakeTokenizer())
    output, stats = pipeline.run_pipeline(raw_path, output_path, stats_path, "fake-tokenizer")
    assert output_path.is_file()
    assert list(pd.read_parquet(output_path).columns) == pipeline.EXPECTED_COLUMNS
    assert stats["token_statistics"]["by_language"]["javascript"]["samples"] == 3
    assert json.loads(stats_path.read_text(encoding="utf-8"))["seed"] == 42
