"""Gộp phát hiện Semgrep (theo dòng) và điểm mô hình (theo hàm) thành danh sách ``Finding`` cho plugin.

Quy tắc ensemble (docs/01 mục 4.1): Semgrep và mô hình cùng báo -> rủi ro cao; một bên báo -> rủi ro vừa.
Cụ thể:
- Điểm mô hình p được quy đổi sao cho ngưỡng chọn trên val (``thr``) ứng với 0.5:
  ``model_score = 0.5 + 0.5 * (p - thr) / (1 - thr)`` nếu p >= thr, ngược lại ``0.5 * p / thr``.
  Nhờ vậy cài đặt ``sic.scan.minScore = 0.5`` của plugin khớp đúng ngưỡng của mô hình.
- Chỉ Semgrep: điểm theo mức nghiêm trọng của luật (ERROR 0.9, WARNING 0.7, INFO 0.5).
- Chỉ mô hình (vượt ngưỡng): điểm ``model_score``.
- Cả hai: ``min(1, max(semgrep, model_score) + 0.1)``, source ``model+semgrep``.
Đây là luật khởi điểm; nhóm cần chọn lại trọng số trên tập val khi làm E6.
"""

from __future__ import annotations

from typing import Any, Optional

from app.parser import format_function_name, innermost_function
from app.scanner.semgrep_runner import SemgrepHit


def calibrate_model_score(p: float, thr: float) -> float:
    thr = min(max(thr, 1e-6), 1 - 1e-6)
    if p >= thr:
        return round(0.5 + 0.5 * (p - thr) / (1 - thr), 4)
    return round(0.5 * p / thr, 4)


def _finding(
    file: str,
    function: Optional[str],
    start: int,
    end: int,
    score: float,
    source: str,
    cwe: Optional[str],
    lines: list[int],
    message: str,
    model_prob: Optional[float] = None,
) -> dict:
    d = {
        "file": file,
        "function": function,
        "start_line": start,
        "end_line": end,
        "cwe": cwe,
        "score": round(min(1.0, max(0.0, score)), 4),
        "source": source,
        "suspicious_lines": sorted(set(lines)),
        "message": message,
    }
    if model_prob is not None:
        d["model_probability"] = round(model_prob, 4)
    return d


def semgrep_findings(path: str, functions: list[dict[str, Any]], hits: list[SemgrepHit]) -> list[dict]:
    """Đợt 1: chỉ có Semgrep. Gom các phát hiện cùng hàm thành một finding."""
    return combine(path, functions, hits, model_probs=None, threshold=0.5)


def combine(
    path: str,
    functions: list[dict[str, Any]],
    hits: list[SemgrepHit],
    model_probs: Optional[dict[str, float]],
    threshold: float,
) -> list[dict]:
    """``model_probs``: map mã băm hàm -> xác suất có lỗi (None nếu chưa có mô hình)."""
    by_func: dict[Optional[int], list[SemgrepHit]] = {}
    index = {id(f): i for i, f in enumerate(functions)}
    for h in hits:
        f = innermost_function(functions, h.start_line)
        by_func.setdefault(index[id(f)] if f is not None else None, []).append(h)

    findings: list[dict] = []

    # Phát hiện Semgrep nằm ngoài mọi hàm (mức module): báo theo đúng dòng
    for h in by_func.pop(None, []):
        findings.append(
            _finding(path, None, h.start_line, h.end_line, h.score, "semgrep", h.cwe,
                     list(range(h.start_line, h.end_line + 1)), f"[{h.rule_id}] {h.message}")
        )

    for i, f in enumerate(functions):
        f_hits = by_func.get(i, [])
        p = model_probs.get(f["code_hash"]) if model_probs is not None else None
        model_flag = p is not None and p >= threshold
        if not f_hits and not model_flag:
            continue

        lines: list[int] = []
        for h in f_hits:
            lines.extend(range(h.start_line, h.end_line + 1))
        sem_score = max((h.score for h in f_hits), default=0.0)
        cwe = next((h.cwe for h in sorted(f_hits, key=lambda x: -x.score) if h.cwe), None)
        msgs = [f"[{h.rule_id}] {h.message}" for h in f_hits]
        display_name = format_function_name(f)

        if f_hits and model_flag:
            ms = calibrate_model_score(p, threshold)
            score, source = min(1.0, max(sem_score, ms) + 0.1), "model+semgrep"
            msgs.append(f"Mô hình cũng đánh giá hàm này có khả năng chứa lỗ hổng (xác suất {p:.2f}).")
        elif f_hits:
            score, source = sem_score, "semgrep"
        else:
            score, source = calibrate_model_score(p, threshold), "model"
            msgs.append(
                f"Mô hình đánh giá hàm '{display_name}' có khả năng chứa lỗ hổng (xác suất {p:.2f}, ngưỡng {threshold:.2f})."
            )
            lines = [f["start_line"]]  # TODO(XAI): thay bằng explain_lines() khi có

        findings.append(_finding(path, display_name, f["start_line"], f["end_line"], score, source, cwe, lines,
                                 " ".join(msgs), model_prob=p))
    return findings
