import hashlib
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from clean_and_split_java import (
    EXPECTED_COLUMNS,
    clean_and_deduplicate,
    format_standard_schema,
    normalize_commit_date,
    normalize_cwe,
    split_by_project,
    validate_standard_df,
)
from eval_baseline_and_stats import wrap_java_for_semgrep


def _make_row(
    raw_id: str,
    code: str,
    label: int,
    cwe: str = "CWE-89",
    project: str = "https://github.com/org/repo1",
    commit_hash: str = "hash1",
    commit_date: str = "2023-02-13 09:43:43-08:00",
    cve_id: str = "CVE-2023-0001",
) -> dict:
    return {
        "id": raw_id,
        "language": "java",
        "code": code,
        "label": label,
        "cwe": cwe,
        "cve_id": cve_id,
        "project": project,
        "commit_date": commit_date,
        "source": "CVEfixes_v1.0.8",
        "split": "",
        "commit_hash": commit_hash,
    }


def test_clean_and_deduplicate_removes_short_dups_and_conflicting_labels():
    vuln_code = (
        "public void query(String name) {\n"
        "    String sql = \"SELECT * FROM u WHERE n='\" + name + \"'\";\n"
        "    exec(sql);\n"
        "}"
    )
    safe_code = (
        "public void query(String name) {\n"
        "    PreparedStatement ps = conn.prepareStatement(\"SELECT * FROM u WHERE n=?\");\n"
        "    ps.setString(1, name);\n"
        "}"
    )
    unchanged_code = (
        "public String getName() {\n"
        "    // helper unchanged in commit\n"
        "    return this.name;\n"
        "}"
    )
    short_code = "public int x() { return 1; }"

    df_raw = pd.DataFrame(
        [
            _make_row("cvefixes_1", vuln_code, label=1),
            # Exact duplicate after CRLF normalization -> must be deduplicated
            _make_row("cvefixes_2", vuln_code.replace("\n", "\r\n") + "  \n", label=1),
            _make_row("cvefixes_3", safe_code, label=0),
            # Conflicting labels (both 1 and 0 for identical code) -> both must be dropped
            _make_row("cvefixes_4", unchanged_code, label=1),
            _make_row("cvefixes_5", unchanged_code, label=0),
            # Too short (< 3 lines) -> must be dropped
            _make_row("cvefixes_6", short_code, label=0),
        ]
    )

    cleaned, stats = clean_and_deduplicate(df_raw, min_chars=20, min_lines=3)

    assert stats["raw_count"] == 6
    assert stats["dropped_short"] == 1
    assert stats["dropped_conflicting_labels"] == 2
    assert stats["dropped_same_label_dups"] == 1
    assert stats["clean_count"] == 2
    assert len(cleaned) == 2
    assert set(cleaned["label"].tolist()) == {0, 1}


@pytest.mark.parametrize(
    "raw_cwe,label,expected",
    [
        ("CWE-89", 0, "NONE"),
        ("Unknown", 0, "NONE"),
        ("CWE-89", 1, "CWE-89"),
        ("NVD-CWE-Other,CWE-79", 1, "CWE-79"),
        ("CWE-20,CWE-89", 1, "CWE-20"),
        ("NVD-CWE-noinfo", 1, "UNKNOWN"),
        ("NVD-CWE-Other", 1, "UNKNOWN"),
        ("Unknown", 1, "UNKNOWN"),
        ("", 1, "UNKNOWN"),
    ],
)
def test_normalize_cwe_handles_safe_multi_and_nvd_placeholders(raw_cwe, label, expected):
    assert normalize_cwe(raw_cwe, label) == expected


@pytest.mark.parametrize(
    "raw_date,expected",
    [
        ("2023-02-13 09:43:43-08:00", "2023-02-13"),
        ("2021-10-18T10:23:06Z", "2021-10-18"),
        ("", ""),
        (None, ""),
        ("invalid-date", ""),
    ],
)
def test_normalize_commit_date_extracts_iso_date(raw_date, expected):
    assert normalize_commit_date(raw_date) == expected


def test_split_by_project_prevents_project_and_commit_leakage_and_formats_10_columns():
    rows = []
    for idx in range(1, 21):
        proj = f"https://github.com/org/project_{idx:02d}"
        ch = f"commit_{idx:02d}"
        rows.append(
            _make_row(
                f"cvefixes_{idx}_before",
                f"public void vuln_{idx}(String a) {{\n    String q = a;\n    run(q);\n}}",
                label=1,
                cwe="NVD-CWE-Other,CWE-89",
                project=proj,
                commit_hash=ch,
            )
        )
        rows.append(
            _make_row(
                f"cvefixes_{idx}_after",
                f"public void safe_{idx}(String a) {{\n    String q = sanitize(a);\n    run(q);\n}}",
                label=0,
                cwe="CWE-89",
                project=proj,
                commit_hash=ch,
            )
        )

    df_clean, _ = clean_and_deduplicate(pd.DataFrame(rows))
    df_split = split_by_project(df_clean, seed=42, ratios=(0.70, 0.15, 0.15))

    assert set(df_split["split"].unique()) == {"train", "val", "test"}

    # Zero project overlap across splits
    train_p = set(df_split[df_split["split"] == "train"]["project"])
    val_p = set(df_split[df_split["split"] == "val"]["project"])
    test_p = set(df_split[df_split["split"] == "test"]["project"])
    assert train_p.isdisjoint(val_p)
    assert train_p.isdisjoint(test_p)
    assert val_p.isdisjoint(test_p)

    # Zero commit_hash split separation (before & after stay together)
    splits_per_commit = df_split.groupby("commit_hash")["split"].nunique()
    assert (splits_per_commit == 1).all()

    df_final = format_standard_schema(df_split)
    assert list(df_final.columns) == EXPECTED_COLUMNS
    assert "commit_hash" not in df_final.columns
    assert df_final["label"].dtype == "int64"
    assert set(df_final[df_final["label"] == 0]["cwe"].unique()) == {"NONE"}
    assert set(df_final[df_final["label"] == 1]["cwe"].unique()) == {"CWE-89"}
    assert set(df_final["source"].unique()) == {"cvefixes"}
    assert df_final["id"].iloc[0] == "java_cvefixes_000001"

    # Must pass all 7 mandatory checklist validations
    validate_standard_df(df_final)


def test_wrap_java_for_semgrep_wraps_bare_method_and_keeps_full_class():
    bare_method = (
        "public void findUser(String user) {\n"
        "    stmt.execute(\"SELECT * FROM users WHERE u='\" + user + \"'\");\n"
        "}"
    )
    wrapped = wrap_java_for_semgrep(bare_method, class_name="Sample_1")
    assert "public class Sample_1 {" in wrapped
    assert bare_method in wrapped

    already_class = "public class Existing {\n    void f() {}\n}"
    assert wrap_java_for_semgrep(already_class, class_name="Sample_2") == already_class


def test_split_by_project_preserves_project_diversity_under_skewed_sizes():
    rows = []
    # 2 giant projects + 38 smaller projects (mirrors real CVEfixes skew)
    project_sizes = [("giant_1", 120), ("giant_2", 90)] + [
        (f"proj_{i:02d}", 10) for i in range(1, 39)
    ]
    uid = 0
    for proj_name, count in project_sizes:
        for j in range(count):
            uid += 1
            rows.append(
                _make_row(
                    f"cvefixes_{uid}",
                    f"public void fn_{uid}(String x) {{\n    int a = {uid};\n    sink(x, a);\n}}",
                    label=j % 2,
                    project=f"https://github.com/org/{proj_name}",
                    commit_hash=f"{proj_name}_c{j // 2}",
                )
            )

    df_clean, _ = clean_and_deduplicate(pd.DataFrame(rows))
    df_split = split_by_project(df_clean, seed=42, ratios=(0.70, 0.15, 0.15))

    val_projects = df_split[df_split["split"] == "val"]["project"].nunique()
    test_projects = df_split[df_split["split"] == "test"]["project"].nunique()
    # Neither val nor test should be monopolized by just 1-2 giant projects
    assert val_projects >= 4, f"Expected >= 4 projects in val, got {val_projects}"
    assert test_projects >= 4, f"Expected >= 4 projects in test, got {test_projects}"

