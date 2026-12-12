"""Quản lý job quét chạy nền: tạo job, theo dõi tiến độ, hủy, trả kết quả 2 đợt.

Đợt 1 (nhanh): tree-sitter tách hàm + Semgrep cho cả lô -> findings có ngay.
Đợt 2 (chậm): mô hình chấm từng hàm (có cache theo mã băm hàm) -> ensemble thay thế kết quả đợt 1.
Lưu trong bộ nhớ (đủ cho 1 máy dev/demo); khởi động lại service thì mất job cũ.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Optional

from app.config import settings
from app.model.predictor import predictor
from app.parser import extract_functions, language_from_path, normalize_language
from app.scanner import ensemble
from app.scanner.semgrep_runner import SemgrepHit, run_semgrep

log = logging.getLogger(__name__)

JOB_TTL_SECONDS = 3600
MAX_JOBS_KEPT = 200


@dataclass
class ScanJob:
    id: str
    files: list[tuple[str, str, str]]  # (path, language, content)
    status: str = "queued"  # queued | running | done | cancelled | failed
    phase: str = "queued"  # queued | parsing | semgrep | model | xai | done
    done: int = 0
    total: int = 0
    findings: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: Optional[str] = None
    model_used: bool = False
    timings_ms: dict = field(default_factory=dict)  # thời gian từng pha, dùng để đo độ trễ cho báo cáo
    functions: int = 0
    created_at: float = field(default_factory=time.time)
    finished_at: Optional[float] = None
    cancel_event: threading.Event = field(default_factory=threading.Event)

    def to_dict(self) -> dict:
        return {
            "scan_id": self.id,
            "status": self.status,
            "phase": self.phase,
            "progress": {"done": self.done, "total": self.total},
            "findings": sorted(self.findings, key=lambda f: (-f["score"], f["file"], f["start_line"])),
            "model_used": self.model_used,
            "functions": self.functions,
            "timings_ms": self.timings_ms,
            "warnings": self.warnings,
            "error": self.error,
        }


class ProbCache:
    """Cache xác suất mô hình theo (ngôn ngữ, mã băm hàm) — quét lại nhanh khi code không đổi."""

    def __init__(self, max_items: int = 50_000) -> None:
        self._d: dict[tuple[str, str], float] = {}
        self._lock = threading.Lock()
        self.max_items = max_items

    def get(self, lang: str, h: str) -> Optional[float]:
        with self._lock:
            return self._d.get((lang, h))

    def put(self, lang: str, h: str, p: float) -> None:
        with self._lock:
            if len(self._d) >= self.max_items:
                self._d.clear()
            self._d[(lang, h)] = p

    def __len__(self) -> int:
        return len(self._d)


class ScanManager:
    def __init__(self, max_workers: int = 2) -> None:
        self._jobs: dict[str, ScanJob] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="scan")
        self.cache = ProbCache()
        self.xai_cache: dict[tuple[str, str], list] = {}

    # ---------- API công khai ----------
    def submit(self, files: list[tuple[str, str, str]], warnings: Optional[list[str]] = None) -> ScanJob:
        job = ScanJob(id=uuid.uuid4().hex[:16], files=files, total=len(files), warnings=list(warnings or []))
        with self._lock:
            self._gc()
            self._jobs[job.id] = job
        self._pool.submit(self._run, job)
        return job

    def get(self, scan_id: str) -> Optional[ScanJob]:
        with self._lock:
            return self._jobs.get(scan_id)

    def cancel(self, scan_id: str) -> Optional[ScanJob]:
        job = self.get(scan_id)
        if job is None:
            return None
        if job.status in {"queued", "running"}:
            job.cancel_event.set()
            job.status = "cancelled"
            job.finished_at = time.time()
        return job

    # ---------- xử lý ----------
    def _gc(self) -> None:
        now = time.time()
        stale = [k for k, j in self._jobs.items() if j.finished_at and now - j.finished_at > JOB_TTL_SECONDS]
        for k in stale:
            del self._jobs[k]
        if len(self._jobs) > MAX_JOBS_KEPT:
            for k in sorted(self._jobs, key=lambda k: self._jobs[k].created_at)[: len(self._jobs) - MAX_JOBS_KEPT]:
                del self._jobs[k]

    def _run(self, job: ScanJob) -> None:
        if job.cancel_event.is_set():
            return
        job.status, job.phase = "running", "parsing"
        try:
            self._scan(job)
            if not job.cancel_event.is_set():
                job.status, job.phase = "done", "done"
        except Exception as e:  # noqa: BLE001
            log.exception("Scan %s lỗi", job.id)
            job.status, job.error = "failed", f"{type(e).__name__}: {e}"
        finally:
            job.finished_at = job.finished_at or time.time()

    def _scan(self, job: ScanJob) -> None:
        t0 = time.perf_counter()

        def mark(phase: str) -> None:
            nonlocal t0
            now = time.perf_counter()
            job.timings_ms[phase] = int((now - t0) * 1000)
            t0 = now

        # 1) Tách hàm
        parsed: dict[str, tuple[str, list[dict[str, Any]]]] = {}
        for path, lang, content in job.files:
            if job.cancel_event.is_set():
                return
            try:
                parsed[path] = (lang, extract_functions(content, lang, path))
            except Exception as e:  # noqa: BLE001 — file lỗi không làm hỏng cả job
                job.warnings.append(f"{path}: không tách được hàm ({e})")
                parsed[path] = (lang, [])

        job.functions = sum(len(fs) for _, fs in parsed.values())
        mark("parse")

        # 2) Semgrep cả lô -> đợt 1
        job.phase = "semgrep"
        hits_by_file: dict[str, list[SemgrepHit]] = {p: [] for p in parsed}
        try:
            for h in run_semgrep([(p, c) for p, _, c in job.files]):
                hits_by_file.setdefault(h.path, []).append(h)
        except Exception as e:  # noqa: BLE001 — vẫn chạy tiếp mô hình
            job.warnings.append(f"Semgrep không chạy được: {e}")
        if job.cancel_event.is_set():
            return
        job.findings = [
            f for p, (_, funcs) in parsed.items() for f in ensemble.semgrep_findings(p, funcs, hits_by_file.get(p, []))
        ]
        mark("semgrep")

        # 3) Mô hình -> đợt 2
        langs = {lang for lang, _ in parsed.values()}
        if not any(predictor.is_available(lang) for lang in langs):
            job.done = job.total
            return
        job.phase = "model"
        job.model_used = True
        merged: list[dict] = []
        for path, (lang, funcs) in parsed.items():
            if job.cancel_event.is_set():
                return
            probs: Optional[dict[str, float]] = None
            if predictor.is_available(lang):
                probs = {}
                todo = []
                for f in funcs:
                    h = f["code_hash"]
                    cached = self.cache.get(lang, h)
                    if cached is None:
                        todo.append(f)
                    else:
                        probs[h] = cached
                if todo:
                    out = predictor.predict([f["code"] for f in todo], lang) or []
                    for f, p in zip(todo, out):
                        h = f["code_hash"]
                        probs[h] = p
                        self.cache.put(lang, h, p)
            merged.extend(
                ensemble.combine(
                    path,
                    funcs,
                    hits_by_file.get(path, []),
                    probs,
                    predictor.threshold_for(lang),
                    high_model_threshold=settings.ensemble_high_model_threshold,
                    fusion_weight=settings.ensemble_fusion_weight,
                    fusion_threshold=settings.ensemble_fusion_threshold,
                )
            )
            job.done += 1
        job.findings = merged
        mark("model")

        # 4) XAI cho top-N phát hiện có mô hình tham gia -> tô dòng đáng ngờ
        if settings.xai_top_n <= 0:
            return
        job.phase = "xai"
        funcs_by_key = {(p, f["start_line"], f["end_line"]): (lang, f) for p, (lang, fs) in parsed.items() for f in fs}
        targets = sorted((f for f in merged if f["source"] in {"model", "model+semgrep"}), key=lambda f: -f["score"])
        for finding in targets[: settings.xai_top_n]:
            if job.cancel_event.is_set():
                return
            entry = funcs_by_key.get((finding["file"], finding["start_line"], finding["end_line"]))
            if entry is None:
                continue
            lang, func = entry
            key = ("xai:" + lang, func["code_hash"])
            lines = self.xai_cache.get(key)
            if lines is None:
                lines = predictor.explain_lines(func["code"], lang) or []
                self.xai_cache[key] = lines
            if not lines:
                continue
            code_start = func["start_line"]
            xai_lines = [code_start + i for i, _ in lines]
            finding["xai_lines"] = xai_lines
            if finding["source"] == "model":
                finding["suspicious_lines"] = sorted(set(xai_lines))
                finding["message"] += " Dòng ảnh hưởng nhiều nhất tới dự đoán: " + ", ".join(map(str, xai_lines)) + "."
        mark("xai")


def prepare_files(raw_files: list[dict]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Kiểm tra và chuẩn hóa danh sách file plugin gửi lên. Trả (files hợp lệ, cảnh báo)."""
    files: list[tuple[str, str, str]] = []
    warnings: list[str] = []
    for item in raw_files[: settings.max_files_per_scan]:
        path, content = item["path"], item["content"]
        lang = normalize_language(item.get("language") or "") or (language_from_path(path) or "")
        if lang not in {"python", "java", "javascript", "typescript"}:
            lang = language_from_path(path) or ""
        if not lang:
            warnings.append(f"{path}: bỏ qua, ngôn ngữ không hỗ trợ")
            continue
        if len(content.encode("utf-8")) > settings.max_file_bytes:
            warnings.append(f"{path}: bỏ qua, file lớn hơn {settings.max_file_bytes // 1024} KB")
            continue
        files.append((path, lang, content))
    if len(raw_files) > settings.max_files_per_scan:
        warnings.append(f"Chỉ quét {settings.max_files_per_scan} file đầu tiên")
    return files, warnings


scan_manager = ScanManager()
