"""Mã demo an toàn: dùng để kiểm tra plugin không gạch chân nhầm file không có lỗi."""
from typing import Iterable


def average(values: Iterable[float]) -> float:
    items = list(values)
    if not items:
        raise ValueError("Danh sách rỗng")
    return sum(items) / len(items)


def slugify(title: str) -> str:
    return "-".join(title.lower().split())
