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
    high_model_threshold: float = 0.70,
    fusion_weight: float = 0.1,
    fusion_threshold: float = 0.09,
) -> list[dict]:
    """Gộp kết quả Semgrep + mô hình theo cấu hình Hybrid Ensemble 2 tầng (E6):
    - Tầng HIGH/CRITICAL (E6b_and): Semgrep hit VÀ `ai_prob >= high_model_threshold` (0.70).
    - Tầng MEDIUM/REVIEW (E6c_fusion): Semgrep hit HOẶC `fusion_score = ai_prob + 0.1 * semgrep_score >= 0.09`
      (nếu checkpoint riêng ngôn ngữ có `threshold > fusion_threshold`, giữ `max(threshold, fusion_threshold)`).
    """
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

    effective_model_thr = max(threshold, fusion_threshold) if threshold <= 0.05 else threshold

    for i, f in enumerate(functions):
        f_hits = by_func.get(i, [])
        p = model_probs.get(f["code_hash"]) if model_probs is not None else None
        sem_score = max((h.score for h in f_hits), default=0.0)
        fusion_score = (p if p is not None else 0.0) + fusion_weight * sem_score

        high_tier = bool(f_hits and p is not None and p >= high_model_threshold)
        model_flag = p is not None and (p >= effective_model_thr or fusion_score >= fusion_threshold)
        if not f_hits and not model_flag:
            continue

        lines: list[int] = []
        for h in f_hits:
            lines.extend(range(h.start_line, h.end_line + 1))
        cwe = next((h.cwe for h in sorted(f_hits, key=lambda x: -x.score) if h.cwe), None)
        msgs = [f"[{h.rule_id}] {h.message}" for h in f_hits]
        display_name = format_function_name(f)

        if high_tier or (f_hits and model_flag):
            ms = calibrate_model_score(p, effective_model_thr)
            score = min(1.0, max(sem_score, ms) + (0.15 if high_tier else 0.10))
            source = "model+semgrep"
            tier_label = "HIGH/CRITICAL" if high_tier else "MEDIUM/REVIEW"
            msgs.append(
                f"[{tier_label}] Mô hình cũng đánh giá hàm này có khả năng chứa lỗ hổng (xác suất {p:.2f})."
            )
        elif f_hits:
            score, source = sem_score, "semgrep"
        else:
            score, source = calibrate_model_score(p, effective_model_thr), "model"
            msgs.append(
                f"[MEDIUM/REVIEW] Mô hình đánh giá hàm '{display_name}' có khả năng chứa lỗ hổng "
                f"(xác suất {p:.2f}, ngưỡng {effective_model_thr:.2f})."
            )
            lines = [f["start_line"]]  # TODO(XAI): thay bằng explain_lines() khi có

        findings.append(_finding(path, display_name, f["start_line"], f["end_line"], score, source, cwe, lines,
                                 " ".join(msgs), model_prob=p))
    return findings
