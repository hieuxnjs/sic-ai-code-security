# SIC Code Assistant — Final 3D Web Presentation (Projector-Ready · 17/17 Slides)

Ứng dụng thuyết trình Web 3D chuẩn máy chiếu (`1920x1080` tự scale, font chữ lớn) cho bản hoàn thiện cuối khóa đồ án **SIC Code Assistant** (Samsung Innovation Campus – AI).

## Cấu trúc 17 Slide hoàn chỉnh
- **Slides 01–04:** Giới thiệu & Nhóm thực hiện, Vấn đề (Recall 2D), Mục tiêu & Phạm vi 4 ngôn ngữ, Kiến trúc tổng thể & 2 Luồng xử lý (CSS 3D TiltCards + SVG động).
- **Slides 05–08:** Dữ liệu CVEfixes v1.0.8 (`26.650` hàm) & 4 Kỷ luật chống leakage, Pipeline & Lộ trình `E1–E7`, Kết quả E3 Python & Java (3 seed), Đối chứng E4 UniXcoder vs E5 CodeBERT & quyết định triển khai 1 checkpoint.
- **Slides 09–12:** Hybrid Ensemble 2 tầng E6 (Venn 2D Emerald), Đối chứng LLM Zero-shot E7 (`gemini-2.5-flash`), Benchmark CPU (`FP32` vs `INT8`) & XAI `Line-Occlusion`, Quét thực tế OWASP WebGoat (`CWE-502`).
- **Slides 13–17:** Mockup VS Code tương tác & Demo 5–7 phút, Phòng thủ 4 lớp & Triển khai Docker (`29 passed`), Hạn chế trung thực & Giảm thiểu, Kết luận & Lộ trình, Q&A 9 thẻ phản biện tương tác.

## Cài đặt & Chạy

```bash
cd ~/SLIDES_sic-code-assistant
npm install
npm run build
npm run dev
```

## Phím tắt thuyết trình
- `←` / `→`, `Space`, cuộn chuột (debounce 600ms): Chuyển slide (Shared-Element Morph + Camera 3D lerp)
- `G`: Mở Grid Overview 17 slide
- `N`: Bật / tắt Presenter Notes (lời dẫn 20–40 giây)
- `F`: Toàn màn hình 16:9
- `B`: Bật / tắt nền 3D WebGL (chuyển sang nền gradient tĩnh tiết kiệm pin)
