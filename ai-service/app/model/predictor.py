"""Bọc checkpoint UniXcoder fine-tune: ``predict(codes, language) -> list[float]``.

- Nạp mô hình MỘT lần (lazy) từ ``MODEL_CHECKPOINT_DIR`` (thư mục ``best_model`` do ``ml/train.py`` lưu,
  gồm ``config.json``, trọng số và tokenizer).
- Cắt hàm dài giống hệt lúc huấn luyện (``head`` hoặc ``head_tail``, tối đa 512 token) để điểm khớp với
  ngưỡng đã chọn trên tập val.
- Nếu không có torch/transformers hoặc không có checkpoint, ``is_available()`` trả False và luồng quét
  vẫn chạy với Semgrep (yêu cầu độ tin cậy trong docs/01).

Hỗ trợ 1 checkpoint chung, hoặc checkpoint riêng từng ngôn ngữ bằng thư mục con
``<MODEL_CHECKPOINT_DIR>/<language>/`` (ví dụ ``checkpoints/unixcoder_best/python``).
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any, Optional, Sequence

from app.config import settings

log = logging.getLogger(__name__)


class _Loaded:
    def __init__(self, model: Any, tokenizer: Any, max_length: int, path: Path) -> None:
        self.model = model
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.path = path


class Predictor:
    def __init__(self, checkpoint_dir: Path, strategy: str, max_length: int, enabled: bool = True) -> None:
        self.checkpoint_dir = checkpoint_dir
        self.strategy = strategy
        self.max_length = max_length
        self.enabled = enabled
        self._lock = threading.Lock()
        self._cache: dict[str, Optional[_Loaded]] = {}
        self.last_error: Optional[str] = None

    # ---------- nạp mô hình ----------
    def _checkpoint_for(self, language: str) -> Optional[Path]:
        per_lang = self.checkpoint_dir / language
        if (per_lang / "config.json").is_file():
            return per_lang
        if (self.checkpoint_dir / "config.json").is_file():
            return self.checkpoint_dir
        return None

    def _load(self, language: str) -> Optional[_Loaded]:
        if not self.enabled:
            return None
        path = self._checkpoint_for(language)
        if path is None:
            return None
        key = str(path)
        with self._lock:
            if key in self._cache:
                return self._cache[key]
            try:
                import torch
                from transformers import AutoModelForSequenceClassification, AutoTokenizer

                torch.set_num_threads(max(1, torch.get_num_threads()))
                tokenizer = AutoTokenizer.from_pretrained(str(path))
                model = AutoModelForSequenceClassification.from_pretrained(str(path))
                model.eval()
                max_len = self._effective_max_length(model.config)
                loaded: Optional[_Loaded] = _Loaded(model, tokenizer, max_len, path)
                log.info("Đã nạp mô hình từ %s (max_length=%d)", path, max_len)
            except Exception as e:  # noqa: BLE001 — thiếu thư viện / checkpoint hỏng: chạy tiếp không có mô hình
                self.last_error = f"{type(e).__name__}: {e}"
                log.warning("Không nạp được mô hình từ %s: %s", path, self.last_error)
                loaded = None
            self._cache[key] = loaded
            return loaded

    def _effective_max_length(self, config: Any) -> int:
        # Giống ml/evaluate.py: RoBERTa có position_ids bắt đầu từ pad_token_id + 1
        max_pos = getattr(config, "max_position_embeddings", None)
        if max_pos is None:
            return self.max_length
        pad_id = getattr(config, "pad_token_id", 1)
        safe = int(max_pos) - (int(pad_id) + 1) if getattr(config, "model_type", "") == "roberta" else int(max_pos)
        return min(self.max_length, max(1, safe))

    def threshold_for(self, language: str) -> float:
        """Ngưỡng cho ngôn ngữ: MODEL_THRESHOLDS > metrics_summary.json của checkpoint > MODEL_THRESHOLD_DEFAULT."""
        if language in settings.model_thresholds:
            return settings.model_thresholds[language]
        path = self._checkpoint_for(language)
        if path is not None:
            for cand in (path / "metrics_summary.json", path.parent / "metrics_summary.json"):
                if cand.is_file():
                    try:
                        thr = json.loads(cand.read_text(encoding="utf-8"))["threshold_selection"]["threshold"]
                        return float(thr)
                    except (KeyError, ValueError, TypeError, OSError):
                        log.warning("Không đọc được ngưỡng trong %s", cand)
                    break
        return settings.model_threshold

    def warmup(self, languages: Sequence[str] = ("python",)) -> None:
        for lang in languages:
            self._load(lang)

    def is_available(self, language: str = "python") -> bool:
        return self._load(language) is not None

    def loaded_paths(self) -> list[str]:
        return [str(v.path) for v in self._cache.values() if v is not None]

    # ---------- suy luận ----------
    def _encode(self, loaded: _Loaded, code: str) -> list[int]:
        tok = loaded.tokenizer
        cls_id = tok.cls_token_id if tok.cls_token_id is not None else tok.bos_token_id
        sep_id = tok.sep_token_id if tok.sep_token_id is not None else tok.eos_token_id
        n_special = int(cls_id is not None) + int(sep_id is not None)
        budget = max(1, loaded.max_length - n_special)
        ids = tok.encode(code, add_special_tokens=False)
        if len(ids) > budget:
            if self.strategy == "head_tail":
                head = budget // 2
                ids = ids[:head] + ids[-(budget - head):]
            else:
                ids = ids[:budget]
        seq = ([int(cls_id)] if cls_id is not None else []) + ids + ([int(sep_id)] if sep_id is not None else [])
        return seq

    def predict(self, codes: Sequence[str], language: str, batch_size: int = 8) -> Optional[list[float]]:
        """Trả xác suất "có lỗ hổng" cho từng hàm, hoặc None nếu chưa có mô hình."""
        loaded = self._load(language)
        if loaded is None:
            return None
        if not codes:
            return []
        import torch

        pad_id = loaded.tokenizer.pad_token_id if loaded.tokenizer.pad_token_id is not None else 0
        encoded = [self._encode(loaded, c) for c in codes]
        probs: list[float] = []
        with torch.inference_mode():
            for i in range(0, len(encoded), batch_size):
                batch = encoded[i : i + batch_size]
                width = max(len(x) for x in batch)
                ids = torch.tensor([x + [pad_id] * (width - len(x)) for x in batch], dtype=torch.long)
                mask = torch.tensor([[1] * len(x) + [0] * (width - len(x)) for x in batch], dtype=torch.long)
                logits = loaded.model(input_ids=ids, attention_mask=mask).logits
                probs.extend(torch.softmax(logits, dim=-1)[:, 1].tolist())
        return probs


    def explain_lines(self, code: str, language: str, top_k: int = 3, max_lines: int = 60) -> Optional[list[tuple[int, float]]]:
        """XAI bằng che từng dòng (occlusion): bỏ lần lượt từng dòng, đo xác suất giảm bao nhiêu.

        Trả danh sách (chỉ số dòng trong ``code`` tính từ 0, mức đóng góp) của tối đa ``top_k`` dòng làm
        xác suất "có lỗi" giảm nhiều nhất khi bị bỏ. None nếu chưa có mô hình. Không phụ thuộc kiến trúc
        mô hình nên dùng được cho mọi checkpoint; chi phí = số dòng lần suy luận (giới hạn ``max_lines``).
        """
        lines = code.split("\n")
        candidates = [i for i, ln in enumerate(lines) if ln.strip() and i > 0][:max_lines]  # bỏ dòng chữ ký hàm
        if not candidates:
            return []
        variants = [code] + ["\n".join(lines[:i] + lines[i + 1:]) for i in candidates]
        probs = self.predict(variants, language)
        if probs is None:
            return None
        base = probs[0]
        scored = sorted(((i, base - p) for i, p in zip(candidates, probs[1:])), key=lambda x: -x[1])
        return [(i, round(d, 4)) for i, d in scored[:top_k] if d > 0.005]


predictor = Predictor(
    checkpoint_dir=settings.model_checkpoint_dir,
    strategy=settings.model_long_code_strategy,
    max_length=settings.model_max_length,
    enabled=settings.model_enabled,
)


def predict(code: str, language: str) -> Optional[float]:
    """Tiện ích cho 1 hàm (đúng chữ ký ``predict(code, language)`` trong kế hoạch)."""
    out = predictor.predict([code], language)
    return None if out is None else out[0]
