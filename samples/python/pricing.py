"""Hàm nghiệp vụ dùng cho demo "Sinh unit test" và "Gợi ý tối ưu" (không có lỗi bảo mật).

- apply_discount: thiếu kiểm tra đầu vào, vi phạm quy tắc trong .assistant/rules.md
  (giảm 150% cho ra giá âm), nên test sinh theo quy tắc sẽ báo FAIL.
- find_duplicates: đúng nhưng chậm (O(n^2)), dùng để thử gợi ý tối ưu.
"""

from typing import Hashable, Iterable


def apply_discount(price: float, percent: float) -> float:
    """Trả về giá sau khi giảm `percent` phần trăm."""
    return round(price - price * percent / 100, 2)


def find_duplicates(items: Iterable[Hashable]) -> list:
    """Trả về các phần tử xuất hiện từ 2 lần trở lên, theo thứ tự gặp lần đầu."""
    values = list(items)
    result = []
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] == values[j] and values[i] not in result:
                result.append(values[i])
    return result
