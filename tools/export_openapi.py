"""Sinh lại docs/openapi/openapi.yaml từ code FastAPI (app/schemas.py là nguồn chuẩn).

Chạy từ thư mục gốc repo:  python tools/export_openapi.py
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai-service"))

from app.main import app  # noqa: E402

spec = app.openapi()
spec["info"]["version"] = "1.0.0-draft"
out = ROOT / "docs" / "openapi" / "openapi.yaml"
out.write_text(yaml.safe_dump(spec, allow_unicode=True, sort_keys=False), encoding="utf-8")
print(f"Đã ghi {out} ({len(spec['paths'])} endpoint)")
