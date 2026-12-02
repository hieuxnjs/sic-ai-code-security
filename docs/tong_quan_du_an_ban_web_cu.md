# Trợ lý lập trình & kiểm thử tự động

> **Bản cũ (hướng web app + Spring Boot), đã lỗi thời.** Bản hiện hành là `01_tong_quan_he_thong.md`.

*TỔNG QUAN DỰ ÁN*

Phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu hiệu năng mã nguồn theo thời gian thực

Tài liệu nội bộ nhóm  |  Dự án cuối khóa Samsung Innovation Campus (AI)  |  Phiên bản 1.0  |  01/12/2026

> **Cách đọc tài liệu này**
>
> **Phần 1 – Tổng quan:** dự án là gì, làm gì, nằm ở đâu trong quá trình làm phần mềm, gồm những khối nào và nói chuyện với nhau ra sao.
>
> **Phần 2 – Đề cương chi tiết:** những gì phải chốt trước khi code, rồi từng bước xây dựng và việc cần xử lý ở mỗi bước.
>
> Mục nào ghi **[CHỐT]** là quyết định cả nhóm phải thống nhất sớm vì nó ảnh hưởng đến mọi việc phía sau.

## PHẦN 1. TỔNG QUAN DỰ ÁN

### 1. Dự án làm gì?

Đây là một **công cụ web dành cho lập trình viên**. Lập trình viên dán một đoạn code vào trình soạn thảo trên web, bấm “Phân tích”, và trong vài giây nhận được ba loại kết quả:

| Chức năng | Công cụ trả về | Mức ưu tiên |
|---|---|---|
| 1. Phát hiện lỗi bảo mật | Dòng nào nguy hiểm, thuộc loại lỗi gì, xác suất bao nhiêu, nên sửa thế nào. | Trọng tâm (huấn luyện mô hình AI) |
| 2. Sinh unit test | Bộ test tự động cho hàm vừa dán, chạy thử và báo test nào đạt, test nào lỗi. | Mức cơ bản |
| 3. Gợi ý tối ưu hiệu năng | Chỉ ra đoạn code chậm và cách viết nhanh hơn. | Mức cơ bản |

**“Thời gian thực” ở đây nghĩa là gì?** Công cụ tự động phân tích khoảng 1–2 giây sau khi người dùng ngừng gõ (kỹ thuật debounce), không phải từng ký tự. Kết quả nhanh (công cụ quét luật) hiện trước, kết quả chậm hơn (AI, LLM) hiện sau và được cập nhật dần lên màn hình.

##### Ví dụ thực tế

Một lập trình viên Spring Boot đang viết chức năng tìm áo theo tên cho web bán quần áo và dán đoạn code sau vào công cụ:

```
String sql = "SELECT * FROM san_pham WHERE ten = '" + tuKhoa + "'";
return jdbc.query(sql, mapper);
```

Công cụ trả về:

- **Bảo mật:** dòng 1, nghi ngờ **SQL Injection (CWE-89)**, xác suất 87%. Gợi ý dùng truy vấn tham số hóa (`PreparedStatement`).
- **Unit test:** sinh 3 test (từ khóa bình thường, từ khóa rỗng, từ khóa chứa dấu nháy `'`), chạy và báo 1 test không đạt.
- **Hiệu năng:** không có cảnh báo ở đoạn này.

Nếu không có công cụ, lỗi này có thể chỉ bị phát hiện khi kẻ xấu đã nhập `' OR '1'='1` vào ô tìm kiếm và lấy được dữ liệu khách hàng.

### 2. Đặc tả yêu cầu

#### 2.1. Yêu cầu chức năng

| Mã | Yêu cầu | Mức |
|---|---|---|
| FR1 | Nhập code vào trình soạn thảo và chọn ngôn ngữ (Java, JavaScript/TypeScript, Python). | Bắt buộc |
| FR2 | Phân loại hàm “có lỗ hổng / an toàn” kèm điểm xác suất, đánh giá riêng từng ngôn ngữ. | Bắt buộc |
| FR3 | Chỉ ra dòng hoặc đoạn nghi ngờ (giải thích được kết quả) và loại lỗi theo mã CWE. | Nên có |
| FR4 | Giải thích lỗi bằng ngôn ngữ dễ hiểu và đề xuất cách sửa (dùng LLM). | Nên có |
| FR5 | Sinh unit test: pytest (Python), Jest (JS/TS), JUnit (Java). | Bắt buộc (cơ bản) |
| FR6 | Chạy test trong môi trường cách ly (sandbox), báo pass/fail. Làm đầy đủ cho Python; JS và Java nếu còn thời gian. | Bắt buộc với Python |
| FR7 | Gợi ý tối ưu hiệu năng: đo thời gian chạy cơ bản và đề xuất cải tiến. | Bắt buộc (cơ bản) |
| FR8 | Tự phân tích khi ngừng gõ; kết quả trả dần về giao diện. | Nên có |
| FR9 | Đăng nhập và lưu lịch sử các lần phân tích. | Nên có |
| FR10 | Vòng lặp tự sửa test, đo độ bao phủ (coverage), benchmark trước/sau tối ưu. | Mở rộng |

#### 2.2. Yêu cầu phi chức năng

*Các con số dưới đây là mục tiêu đề xuất, cần đo thực tế và điều chỉnh.*

| Nhóm | Yêu cầu |
|---|---|
| Hiệu năng | Công cụ quét luật phản hồi dưới 3 giây; mô hình AI dưới 5 giây với hàm khoảng 100 dòng; LLM dưới 30 giây. |
| Độ chính xác | Báo cáo Precision, Recall, F1, AUC cho từng ngôn ngữ. Ưu tiên Recall vì bỏ sót lỗi bảo mật tốn kém hơn báo nhầm. |
| An toàn khi chạy code | Code của người dùng và code do LLM sinh ra chỉ được chạy trong Docker: giới hạn CPU, RAM, thời gian và không có kết nối mạng. |
| Bảo mật dữ liệu | Khóa API để trong biến môi trường, không đưa vào mã nguồn. Code người dùng chỉ lưu trong lịch sử của chính họ. |
| Khả năng mở rộng | Thêm một ngôn ngữ mới chỉ cần thêm dữ liệu, mô hình và công cụ tương ứng, không phải viết lại toàn hệ thống. |
| Tái lập kết quả | Cố định seed, ghi phiên bản dữ liệu và cấu hình huấn luyện để người khác chạy lại được. |
| Trung thực | Ghi rõ hạn chế (hàm dài bị cắt, phạm vi ngôn ngữ, tỉ lệ báo nhầm) trong báo cáo. |

### 3. Các khái niệm cơ bản cần hiểu

> **Lưu ý quan trọng**
>
> Dự án có **hai loại “ngôn ngữ” khác nhau**, đừng nhầm:
>
> **(a) Ngôn ngữ để xây hệ thống của nhóm:** Java (Spring Boot), React/JavaScript, Python (FastAPI).
>
> **(b) Ngôn ngữ của code được phân tích:** thứ người dùng dán vào, ví dụ Python, Java, JavaScript.
>
> Dữ liệu huấn luyện AI phải khớp với loại **(b)**. Mô hình chỉ học code Python thì không đáng tin khi phân tích code Java.

| Khái niệm | Giải thích ngắn | Ví dụ |
|---|---|---|
| Frontend / Backend / API | Frontend là phần người dùng nhìn và bấm. Backend xử lý nghiệp vụ và lưu dữ liệu. API là “cổng giao tiếp” để các phần gọi nhau. | Web bán quần áo: React hiển thị giỏ hàng, Spring Boot tính tiền và lưu đơn, hai bên gọi nhau qua API. |
| Unit test | Đoạn code nhỏ tự động kiểm tra một hàm chạy đúng không. | Hàm giảm giá: test kiểm tra 100.000đ giảm 20% phải ra 80.000đ. |
| Lỗ hổng bảo mật | Chỗ yếu trong code cho phép kẻ xấu lợi dụng. | Xem hai dòng dưới. |
| SQL Injection | Nối dữ liệu người dùng thẳng vào câu SQL nên kẻ xấu chèn được lệnh riêng. | Nhập `' OR '1'='1` vào ô tìm kiếm để lấy toàn bộ bảng. |
| XSS | Hiển thị nội dung người dùng nhập mà không lọc nên chạy được script lạ trên trình duyệt người khác. | React: dùng `dangerouslySetInnerHTML` với bình luận của khách. |
| CWE / CVE | CWE là danh mục các loại lỗi (SQL Injection là CWE-89). CVE là mã của một lỗi cụ thể đã được công bố. | CVE-xxxx-yyyy là một lỗi thật trong một thư viện thật. |
| Phân tích tĩnh | Công cụ đọc code theo luật có sẵn mà không cần chạy. | Semgrep, Bandit báo “dòng này nối chuỗi vào SQL”. |
| Dataset và nhãn | Tập mẫu code, mỗi mẫu gắn nhãn “có lỗi” hoặc “an toàn” để AI học. | CVEfixes lấy từ các commit sửa lỗi thật. |
| Mức hàm (function-level) | Mỗi mẫu dữ liệu là một hàm, mô hình đánh giá từng hàm. | Dán một hàm → nhận điểm nguy cơ cho hàm đó. |
| Fine-tuning / Transfer learning | Lấy mô hình đã học sẵn kiến thức về code rồi huấn luyện thêm cho bài toán của mình, không train từ đầu. | Lấy CodeBERT biết đọc code, dạy thêm cách phân biệt code có lỗi. |
| CodeBERT / UniXcoder | Mô hình ngôn ngữ nhỏ đã được huấn luyện trên nhiều ngôn ngữ lập trình, huấn luyện được trên GPU miễn phí. | Dùng làm mô hình nền để fine-tune. |
| Precision / Recall / F1 / AUC | Precision: trong số báo lỗi, bao nhiêu đúng. Recall: trong số lỗi thật, bắt được bao nhiêu. F1: trung bình hài hòa. AUC: chất lượng tổng thể của bộ phân loại. | Có 10 lỗi thật, công cụ bắt 8 → Recall 80%. |
| Baseline | Phương pháp đơn giản để so sánh. Không có baseline thì không biết mô hình có thực sự tốt. | Chỉ dùng Semgrep; hoặc TF-IDF + Random Forest. |
| Data leakage | Dữ liệu kiểm tra “lọt” vào dữ liệu huấn luyện làm điểm số cao giả. | Hai hàm gần giống nhau, một ở train và một ở test. |
| XAI (AI giải thích được) | Cho biết vì sao mô hình đưa ra kết luận. | Tô đỏ các dòng mà mô hình chú ý nhất. |
| LLM và prompt | Mô hình ngôn ngữ lớn trả lời theo câu lệnh (prompt) ta viết. | “Viết test pytest cho hàm sau, gồm cả trường hợp biên.” |
| Sandbox (Docker) | Môi trường cách ly để chạy code không tin cậy mà không ảnh hưởng máy chủ. | Chạy test của người dùng trong container không có mạng, tối đa 10 giây. |
| Debounce / SSE | Debounce: chờ người dùng ngừng gõ mới gửi. SSE: máy chủ đẩy kết quả về từng phần. | Kết quả Semgrep hiện sau 1 giây, kết quả LLM hiện sau 15 giây. |

##### Ví dụ unit test cụ thể

Hàm tính tiền sau giảm giá và bộ test (Python/pytest):

```
def tinh_tien(gia, phan_tram_giam):
    return gia - gia * phan_tram_giam / 100

def test_giam_20_phan_tram():
    assert tinh_tien(100000, 20) == 80000          # đạt

def test_giam_150_phai_bao_loi():
    with pytest.raises(ValueError):
        tinh_tien(100000, 150)                      # KHÔNG đạt: hàm trả về -50000
```

Test thứ hai không đạt đã cho thấy hàm thiếu kiểm tra đầu vào. Tìm ra điều này lúc viết code rẻ hơn nhiều so với lúc khách đã dùng mã giảm giá 150%.

### 4. Vai trò của dự án trong phát triển phần mềm thực tế

Lỗi càng phát hiện sớm càng rẻ để sửa. Công cụ của nhóm đứng ở khâu **viết và rà soát code**, trước khi code được kiểm thử và triển khai. Cách làm này thường gọi là shift-left, và nó thuộc nhóm công cụ dành cho lập trình viên như SonarQube, Semgrep, Snyk hay GitHub Copilot.

| Giai đoạn | Làm thủ công hôm nay | Công cụ hỗ trợ thế nào |
|---|---|---|
| Viết code | Tự nhớ các quy tắc an toàn | Cảnh báo lỗi bảo mật ngay khi dán/gõ code |
| Viết test | Mất khoảng 15–20 phút cho mỗi hàm, dễ bỏ sót trường hợp biên | Sinh test trong vài giây, gồm cả trường hợp biên |
| Rà soát (review) | Người review tìm lỗi bằng mắt | Chỉ trước các dòng đáng ngờ để review tập trung hơn |
| Tối ưu | Đo và đoán nguyên nhân chậm | Chỉ ra đoạn chậm và gợi ý cách viết khác |

**Ví dụ hiệu năng:** trang chủ hiển thị 1.000 sản phẩm, code duyệt lồng nhau để kiểm tra sản phẩm nào đang khuyến mãi (1.000 × 1.000 = 1 triệu phép so sánh). Công cụ gợi ý đưa danh sách khuyến mãi vào `HashSet`, còn khoảng 1.000 phép tra cứu.

> Công cụ là **trợ lý**, không thay con người. Mô hình có thể báo nhầm hoặc bỏ sót nên kết quả luôn cần lập trình viên xem xét. Khách mua hàng không thấy công cụ này, họ chỉ hưởng lợi gián tiếp nhờ web ít lỗi hơn.

### 5. Kiến trúc triển khai

```
  Lập trình viên (trình duyệt)
           |
  [1] FRONTEND  React + Monaco Editor
           |  REST (gửi code)   ^ SSE (nhận kết quả từng phần)
           v                    |
  [2] BACKEND  Spring Boot  ----+---- [3] Database (lịch sử, người dùng)
           |  REST/JSON (theo hợp đồng OpenAPI)
           v
  [4] AI SERVICE  FastAPI (Python)
        |-- Module Bảo mật : Semgrep + mô hình fine-tune + (LLM giải thích)
        |-- Module Unit test: LLM sinh test --> chạy trong [5] SANDBOX Docker
        '-- Module Hiệu năng: đo thời gian + LLM gợi ý
```

| Thành phần | Công nghệ | Trách nhiệm |
|---|---|---|
| Frontend | React, Monaco Editor (có thể nhờ AI sinh code giao diện) | Soạn thảo code, debounce, hiển thị kết quả, tô dòng nghi ngờ. |
| Backend | Spring Boot | Đăng nhập, phân quyền, lưu lịch sử, điều phối yêu cầu, đẩy kết quả về bằng SSE. |
| Database | PostgreSQL hoặc MySQL | Lưu người dùng và lịch sử phân tích. |
| AI Service | Python, FastAPI, PyTorch/Hugging Face | Toàn bộ logic AI: mô hình, Semgrep, LLM, sandbox. |
| Sandbox | Docker | Chạy test và code không tin cậy an toàn. |

**[CHỐT]** Nếu nhóm không quen Java, có thể bỏ Spring Boot và để FastAPI làm luôn phần backend. Phương án này tiết kiệm khoảng nửa tuần tích hợp và đề tài không mất điểm.

### 6. Giao tiếp giữa các module

| # | Từ → Đến | Cách giao tiếp | Dữ liệu trao đổi |
|---|---|---|---|
| 1 | React → Spring Boot | HTTPS REST: `POST /api/analyze` | Code, ngôn ngữ |
| 2 | Spring Boot → React | SSE (đẩy từng phần) | Kết quả bảo mật, test, hiệu năng khi có |
| 3 | Spring Boot → FastAPI | HTTP REST, JSON | Code, ngôn ngữ, mã yêu cầu |
| 4 | FastAPI → Semgrep | Gọi chương trình dòng lệnh | File tạm → danh sách phát hiện (JSON) |
| 5 | FastAPI → Mô hình | Gọi hàm trong cùng tiến trình | Token của hàm → xác suất có lỗi |
| 6 | FastAPI → LLM | HTTPS API (hoặc chạy local) | Prompt → văn bản/test sinh ra |
| 7 | FastAPI → Sandbox | Docker SDK | Code + test → kết quả pass/fail |
| 8 | Spring Boot ↔ Database | JDBC/JPA | Lịch sử phân tích |

**Hợp đồng API** là bản mô tả (OpenAPI) khuôn dạng dữ liệu giữa các bên. Cả nhóm chốt nó trong tuần 1 để mỗi người làm song song với dữ liệu giả. Ví dụ rút gọn:

```
Yêu cầu  POST /analyze
{ "language": "java", "code": "String sql = \"SELECT ... \" + tuKhoa ..." }

Phản hồi
{
  "security": { "findings": [ {
      "line": 1, "cwe": "CWE-89", "score": 0.87,
      "source": "model+semgrep",
      "message": "Nối chuỗi vào câu SQL",
      "fix": "Dùng truy vấn tham số hóa" } ] },
  "tests": { "framework": "junit", "passed": 2, "failed": 1 },
  "performance": { "suggestions": [] }
}
```

**Luồng một lần phân tích:** người dùng ngừng gõ → React gửi code → Spring Boot lưu và chuyển sang FastAPI → FastAPI chạy Semgrep (nhanh, đẩy về ngay) → mô hình AI (đẩy về) → LLM và test (chậm, đẩy về sau) → giao diện cập nhật dần.

### 7. Phạm vi dự án

Ngôn ngữ được phân tích tập trung vào ba ngôn ngữ phổ biến trong phát triển web:

| Ngôn ngữ | Lỗi web hay gặp | Công cụ quét luật | Framework test | Mục tiêu hỗ trợ |
|---|---|---|---|---|
| Python (FastAPI, Django) | SQL Injection, command injection, deserialization | Bandit, Semgrep | pytest | Đầy đủ, gồm chạy test |
| JavaScript / TypeScript (Node.js, React) | XSS, lộ khóa API, injection | Semgrep, ESLint (plugin bảo mật) | Jest | Phát hiện lỗi + sinh test; chạy test nếu kịp |
| Java (Spring Boot) | SQL Injection, path traversal, XXE | Semgrep, SpotBugs + FindSecBugs | JUnit | Phát hiện lỗi + sinh test; chạy test nếu kịp |

**[CHỐT]** Mức hỗ trợ cuối cùng của từng ngôn ngữ phụ thuộc vào số mẫu dữ liệu có lỗi đếm được ở tuần 1. Ngôn ngữ nào ít dữ liệu sẽ được ghi rõ là “hỗ trợ thử nghiệm”.

| Trong phạm vi | Ngoài phạm vi (làm thêm nếu còn thời gian) |
|---|---|
| – Phân tích một hàm / một đoạn code mỗi lần<br>– Mô hình phát hiện lỗi bảo mật mức hàm cho 3 ngôn ngữ<br>– Sinh test và hiệu năng ở mức cơ bản<br>– Web có đăng nhập và lịch sử<br>– Đánh giá định lượng so với baseline | – Phân tích cả dự án, luồng dữ liệu qua nhiều file<br>– Tự sửa code và commit<br>– Plugin cho VS Code / IntelliJ<br>– Vòng lặp tự sửa test, coverage, benchmark tự động<br>– C/C++, PHP<br>– Triển khai lên môi trường production<br>– Huấn luyện LLM từ đầu |

**Hạn chế cần nói trước:** mô hình phân loại lỗ hổng mức hàm thường chỉ đạt kết quả vừa phải trên dữ liệu thực, nên nhóm kết hợp mô hình với Semgrep và so sánh có số liệu thay vì hứa độ chính xác cao.

## PHẦN 2. ĐỀ CƯƠNG CHI TIẾT

### 8. Những điều phải chốt trước khi triển khai

Các quyết định này làm trong 3–4 ngày đầu. Nếu để muộn, nhóm sẽ phải làm lại dữ liệu hoặc mô hình.

| # | Quyết định | Đề xuất | Hạn |
|---|---|---|---|
| 1 | [CHỐT] GPU huấn luyện | Kaggle (khoảng 30 giờ GPU/tuần) hoặc Colab | Ngày 1 |
| 2 | Quy ước làm việc nhóm | Git, nhánh `main/dev/feature`, merge qua pull request; phân vai 4 người | Ngày 1 |
| 3 | [CHỐT] Ngôn ngữ phân tích và mức hỗ trợ | Python và JS/TS trước, Java sau; xác nhận bằng số mẫu thực tế | Ngày 2 |
| 4 | [CHỐT] Backend: Spring Boot hay FastAPI | Spring Boot nếu có người quen Java; nếu không thì FastAPI | Ngày 2 |
| 5 | Mức dữ liệu | Mức hàm (function-level) | Ngày 2 |
| 6 | [CHỐT] Nguồn dataset | CVEfixes làm chính; bổ sung nguồn nhỏ theo ngôn ngữ (xem Phụ lục); kiểm tra giấy phép | Ngày 3 |
| 7 | Cách chia dữ liệu | Khử trùng lặp, chia theo dự án hoặc thời gian, không chia ngẫu nhiên | Ngày 3 |
| 8 | Chỉ số và baseline | Precision/Recall/F1/AUC từng ngôn ngữ; baseline Semgrep và TF-IDF + Random Forest | Ngày 3 |
| 9 | LLM dùng cho test/giải thích | API có sẵn nếu thiếu GPU; chạy local nếu có | Ngày 3 |
| 10 | Định nghĩa “mức cơ bản” cho test và hiệu năng | Xem Bước 6 | Ngày 3 |
| 11 | Mô hình nền | UniXcoder hoặc CodeBERT; thử thêm CodeT5+/LoRA nếu dư thời gian | Ngày 4 |
| 12 | [CHỐT] Hợp đồng API (OpenAPI) | Viết ra file, cả nhóm đồng ý | Cuối tuần 1 |

> **Mục tiêu tối thiểu (MVP) cả nhóm cam kết hoàn thành**
>
> Dán code (Python/JS/Java) vào web → nhận cảnh báo bảo mật từ mô hình đã fine-tune → nhận bộ unit test sinh tự động và chạy được (ít nhất với Python) → nhận gợi ý tối ưu cơ bản → có **bảng đánh giá so sánh** mô hình với baseline cho từng ngôn ngữ → có bản demo chạy ổn định và video dự phòng.

### 9. Các bước xây dựng chi tiết

#### Bước 1. Khởi động và chốt nền tảng (Ngày 1–3)

**Mục tiêu:** Mọi người cùng hiểu dự án, có môi trường làm việc chung và chốt các quyết định ở mục 8.

**Việc cần xử lý:**

- Đọc tài liệu này, họp chốt các mục **[CHỐT]**.
- Tạo repo Git, cấu trúc thư mục: `data/`, `ml/`, `ai-service/`, `backend/`, `frontend/`, `docs/`.
- Chuẩn bị GPU (Kaggle/Colab), môi trường Python và Docker.
- Chia vai và đặt mốc kiểm tra hàng tuần.

**Đầu ra:** Repo chạy được trên máy mọi người, bảng phân công, danh sách quyết định đã chốt.

#### Bước 2. Chuẩn bị dữ liệu (Tuần 1)

**Mục tiêu:** Có tập train/validation/test sạch, đúng ngôn ngữ, không rò rỉ.

**Việc cần xử lý:**

- Tải CVEfixes, **đếm số hàm có lỗi và không lỗi theo từng ngôn ngữ** (Python, JS/TS, Java).
- Gán nhãn mức hàm: hàm trước khi sửa là có lỗi, hàm sau khi sửa là an toàn (đối chiếu với tài liệu của dataset để làm đúng).
- Làm sạch: bỏ hàm rỗng, quá ngắn hoặc quá dài, chuẩn hóa định dạng.
- **Khử trùng lặp** (so sánh mã băm nội dung) trước khi chia dữ liệu.
- Chia train/validation/test **theo dự án hoặc theo thời gian**.
- Xử lý mất cân bằng lớp (trọng số lớp hoặc focal loss) vì mẫu có lỗi thường chiếm vài phần trăm.
- Thống kê độ dài token để biết tỉ lệ hàm bị cắt ở giới hạn 512 token.

**Đầu ra:** Bộ dữ liệu đã chia và một trang thống kê dữ liệu (số mẫu theo ngôn ngữ, tỉ lệ lớp, tỉ lệ bị cắt).

> Ví dụ: nếu Python chỉ còn 800 hàm có lỗi, hãy ghi nhận ngay, đánh dấu Python là “thử nghiệm” và dồn sức cho ngôn ngữ nhiều dữ liệu hơn. Phát hiện sớm tốt hơn nhiều so với phát hiện ở tuần 4.

#### Bước 3. Dựng baseline (Tuần 1–2)

**Mục tiêu:** Có mốc so sánh để biết mô hình fine-tune có đáng giá không.

**Việc cần xử lý:**

- Chạy Semgrep (và Bandit cho Python) trên tập test, tính Precision/Recall/F1.
- Baseline học máy cổ điển: TF-IDF trên token code + Random Forest hoặc XGBoost.
- Ghi kết quả vào một bảng chung theo từng ngôn ngữ.

**Đầu ra:** Bảng baseline (đây sẽ là dòng đầu tiên trong bảng so sánh cuối cùng).

#### Bước 4. Fine-tune mô hình (Tuần 2)

**Mục tiêu:** Có mô hình phân loại “hàm có lỗi / an toàn” tốt hơn baseline.

**Việc cần xử lý:**

- Thiết lập Hugging Face: tokenizer, `max_length=512`, dataloader.
- Huấn luyện UniXcoder/CodeBERT với trọng số lớp để xử lý mất cân bằng.
- Điều chỉnh learning rate, batch size, số epoch; dùng early stopping; lưu checkpoint.
- Chọn **ngưỡng phân loại** ưu tiên Recall.
- Thí nghiệm: mô hình riêng từng ngôn ngữ so với mô hình chung (transfer learning).
- Ghi lại cấu hình và seed của mỗi lần chạy để tái lập.

**Đầu ra:** Checkpoint mô hình tốt nhất và nhật ký các thí nghiệm.

#### Bước 5. Đánh giá, giải thích và kết hợp (Tuần 3)

**Mục tiêu:** Có số liệu trung thực và kết quả dễ hiểu cho người dùng.

**Việc cần xử lý:**

- Đánh giá trên tập test: confusion matrix, đường cong ROC, Precision/Recall/F1/AUC riêng từng ngôn ngữ.
- Phân tích lỗi: xem một số trường hợp báo nhầm và bỏ sót để rút ra nhận xét.
- XAI: tô đậm dòng/token mô hình chú ý (attention hoặc SHAP/LIME).
- Kết hợp mô hình với Semgrep (ensemble) và so sánh với từng thành phần riêng.
- Tùy chọn: nối LLM để giải thích lỗi và đề xuất sửa, kèm RAG trên tài liệu CWE/OWASP.

**Đầu ra:** Bảng so sánh: Semgrep, TF-IDF + RF, mô hình fine-tune, ensemble.

#### Bước 6. Dựng AI Service và hai module cơ bản (Tuần 2–3)

**Mục tiêu:** Gói mọi chức năng AI thành dịch vụ FastAPI dùng được.

**Việc cần xử lý:**

- FastAPI với các endpoint: `/analyze`, `/security`, `/tests`, `/performance`; nạp mô hình **một lần** khi khởi động.
- Bao Semgrep thành hàm gọi được, trả kết quả JSON thống nhất.
- Dựng Docker sandbox: giới hạn thời gian, RAM, không mạng.
- **Module test (mức cơ bản):** LLM sinh test → chạy trong sandbox → trả pass/fail. Chưa cần tự sửa test hay đo coverage.
- **Module hiệu năng (mức cơ bản):** đo thời gian chạy (`timeit`/`cProfile`) → LLM gợi ý cải tiến. Chưa cần benchmark tự động trước/sau.
- Xử lý timeout, lỗi LLM, đầu vào bất thường; thêm cache cho kết quả giống nhau.

**Đầu ra:** AI Service chạy được độc lập, kiểm tra được bằng trang Swagger của FastAPI.

> Code do LLM sinh ra và code người dùng dán vào **không bao giờ được chạy ngoài sandbox**.

#### Bước 7. Backend, Frontend và tích hợp (Tuần 1 làm với dữ liệu giả, Tuần 3 nối dữ liệu thật)

**Mục tiêu:** Có sản phẩm chạy từ đầu đến cuối, tránh dồn tích hợp về cuối.

**Việc cần xử lý:**

- Từ hợp đồng OpenAPI, dựng **mock** của AI Service ngay tuần 1 để Frontend và Backend làm song song.
- Frontend (nhờ AI sinh code rồi chỉnh tay): Monaco Editor, chọn ngôn ngữ, debounce, hiển thị kết quả, tô dòng nghi ngờ.
- Backend Spring Boot: đăng nhập, lưu lịch sử, gọi AI Service, đẩy kết quả bằng SSE.
- Tuần 3: thay mock bằng AI Service thật, xử lý các lỗi nối khớp.

**Đầu ra:** Hệ thống chạy từ trình duyệt đến AI Service.

#### Bước 8. Kiểm thử, đánh giá cuối, báo cáo và demo (Tuần 4)

**Mục tiêu:** Chốt kết quả, trình bày thuyết phục và có phương án dự phòng.

**Việc cần xử lý:**

- Chuẩn bị bộ code mẫu cho demo (mỗi ngôn ngữ vài đoạn có lỗi thật, một đoạn an toàn).
- Kiểm thử tích hợp và đo độ trễ thực tế so với yêu cầu phi chức năng.
- Chạy đánh giá cuối và điền bảng số liệu vào báo cáo; nêu rõ hạn chế.
- Viết báo cáo, làm slide, **quay video demo dự phòng**.
- **Đóng băng tính năng từ giữa tuần 4**, chỉ sửa lỗi.

**Đầu ra:** Sản phẩm, báo cáo, slide và video demo.

### 10. Lộ trình 4 tuần

| Tuần | Trọng tâm | Mốc cuối tuần |
|---|---|---|
| 1 | Chốt nền tảng, chuẩn bị dữ liệu, baseline; dựng khung Backend/Frontend với dữ liệu giả; viết hợp đồng API | Có bộ dữ liệu đã chia, bảng baseline, giao diện chạy với mock |
| 2 | Fine-tune mô hình; bắt đầu AI Service, sandbox và hai module cơ bản | Có mô hình đầu tiên và đánh giá lần 1 |
| 3 | Đánh giá sâu, XAI, ensemble; nối mô hình thật vào API; tích hợp toàn hệ thống | Hệ thống chạy từ đầu đến cuối với dữ liệu thật |
| 4 | Đánh giá cuối, sửa lỗi, báo cáo, slide, video demo (đóng băng tính năng giữa tuần) | Nộp sản phẩm và báo cáo |

Nếu còn thời gian, nâng cấp theo thứ tự: vòng lặp sửa test → đo coverage → benchmark trước/sau → thêm ngôn ngữ.

### 11. Phân vai gợi ý cho 4 thành viên

| Vai | Trách nhiệm chính | Bước liên quan |
|---|---|---|
| A – Dữ liệu và baseline | Tải, làm sạch, khử trùng lặp, chia dữ liệu; chạy Semgrep và baseline học máy | 2, 3 |
| B – Mô hình và đánh giá | Fine-tune, thí nghiệm, đánh giá, XAI, ensemble | 4, 5 |
| C – Backend, tích hợp, sandbox | AI Service (FastAPI), Spring Boot, Docker sandbox, nối các khối | 6, 7 |
| D – Frontend, test/hiệu năng, tài liệu | Giao diện, hai module cơ bản, demo, báo cáo, slide | 6, 7, 8 |

Mỗi người có một người dự phòng cho mình. Nên có một người chịu trách nhiệm chính về **tích hợp**, vì lỗi hay xảy ra ở chỗ nối giữa các khối.

### 12. Rủi ro và cách giảm thiểu

| Rủi ro | Cách giảm thiểu |
|---|---|
| Một ngôn ngữ có quá ít dữ liệu có lỗi | Đếm ngay tuần 1; đánh dấu “thử nghiệm”; thử transfer learning từ ngôn ngữ nhiều dữ liệu |
| Điểm mô hình thấp hoặc cao giả | Chia theo dự án/thời gian, khử trùng lặp, so với baseline, báo cáo trung thực từng ngôn ngữ |
| Hàm dài bị cắt ở 512 token | Thống kê tỉ lệ bị cắt; nêu trong hạn chế; thử cắt theo cửa sổ nếu có thời gian |
| LLM chậm hoặc trả lời sai | Trả kết quả nhanh trước; kiểm chứng test bằng cách chạy thật; có cache và timeout |
| Chạy code không tin cậy gây hại | Luôn dùng Docker sandbox, không mạng, giới hạn tài nguyên |
| Tích hợp dồn cuối kỳ | Hợp đồng API và mock từ tuần 1; tích hợp liên tục |
| Thiếu GPU | Dùng Kaggle/Colab; chọn mô hình nhỏ; dùng LLM qua API |
| Làm quá rộng | Giữ MVP; hai module cơ bản chỉ nâng cấp khi phần AI chính đã ổn |

### Phụ lục. Dataset và công cụ gợi ý

*Thông tin dưới đây ghi theo hiểu biết hiện tại. Hãy kiểm tra lại phiên bản, định dạng và giấy phép trước khi tải.*

| Mục đích | Gợi ý | Ghi chú |
|---|---|---|
| Dữ liệu lỗ hổng đa ngôn ngữ | CVEfixes, CrossVul | Điểm xuất phát; lọc theo ngôn ngữ và đếm số mẫu |
| Python | SecurityEval, PySecDB | Nhỏ; SecurityEval hợp làm tập kiểm tra bổ sung |
| Java | Vul4J, OWASP Benchmark | Vul4J nhỏ nhưng chất lượng; OWASP Benchmark là mã tổng hợp |
| C/C++ (nếu mở rộng) | PrimeVul, DiverseVul, Big-Vul, Devign | PrimeVul làm sạch nhãn hơn; Devign và Big-Vul nhãn nhiễu |
| Đánh giá sinh test | HumanEval, MBPP (Python); Methods2Test (Java) | Đo tỉ lệ test chạy được |
| Quét luật | Semgrep, Bandit, ESLint security, SpotBugs + FindSecBugs | Dùng làm baseline và thành phần ensemble |
| Mô hình nền | CodeBERT, UniXcoder, CodeT5+ | Có trên Hugging Face |
