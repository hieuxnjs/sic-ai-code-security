# Quét dự án thật & Kiểm tra thủ công Top-20 — Java (Người 2)

*Ngày kiểm tra:* `2026-12-12` | *Dự án:* WebGoat (`main`, shallow clone) | *Công cụ:* Semgrep registry `p/java`, `p/security-audit`, `p/owasp-top-ten`

## 1. Phương pháp

Chạy Semgrep trên toàn bộ source tree của WebGoat, sắp xếp cảnh báo theo mức nghiêm trọng (`ERROR` trước `WARNING`) rồi kiểm tra thủ công 20 cảnh báo đầu tiên trong source context. Không chạy code dự án; chỉ đọc code và các điều kiện bảo vệ xung quanh dòng bị gắn cờ.

```bash
.venv/bin/semgrep scan --json --quiet --metrics=off \
  --disable-version-check --no-git-ignore \
  --config p/java --config p/security-audit --config p/owasp-top-ten \
  <webgoat-root>
```

- Tổng cảnh báo Semgrep: **72**
- Lỗi parse/scan: **8** (được ghi bởi Semgrep, không nằm trong 20 cảnh báo đầu)
- Top-20 được kiểm tra: **17 đúng cảnh báo, 3 báo nhầm**

## 2. Kết quả kiểm tra thủ công Top-20

| # | File / dòng | CWE | Kết luận | Lý do |
|---:|---|---|---|---|
| 1 | `challenges/challenge5/Assignment5.java:50` | CWE-89 | Đúng | `username_login` và `password_login` được nối trực tiếp vào SQL. |
| 2 | `sqlinjection/advanced/SqlInjectionChallenge.java:61` | CWE-89 | Đúng | `username` từ request được nối vào `checkUserQuery`. |
| 3 | `sqlinjection/introduction/SqlInjectionLesson10.java:56` | CWE-89 | Đúng | `action` từ request được nối vào câu SQL. |
| 4 | `sqlinjection/introduction/SqlInjectionLesson5a.java:52` | CWE-89 | Đúng | `accountName` được nối vào câu SQL. |
| 5 | `sqlinjection/introduction/SqlInjectionLesson5b.java:69` | CWE-89 | Đúng | `name`/`auth_tan` được nối vào câu SQL. |
| 6 | `sqlinjection/introduction/SqlInjectionLesson8.java:62` | CWE-89 | Đúng | `action` được nối vào câu SQL. |
| 7 | `sqlinjection/introduction/SqlInjectionLesson8.java:142` | CWE-89 | Đúng | `queryInjection` từ request được thực thi trực tiếp. |
| 8 | `sqlinjection/introduction/SqlInjectionLesson9.java:65` | CWE-89 | Đúng | `name`/`auth_tan` được nối vào câu SQL. |
| 9 | `challenges/challenge2/ChainedXmlService.java:65` | CWE-611 | Báo nhầm | `DocumentBuilderFactory` có custom `EntityResolver`; resolver giới hạn fetch trong lesson URL và giới hạn số entity. |
| 10 | `challenges/challenge2/ChainedXmlService.java:59` | CWE-611 | Báo nhầm | Cùng ngữ cảnh với #9; external entity được chuyển qua resolver có kiểm soát, không phải entity tự do. |
| 11 | `pathtraversal/ProfileUploadRetrieval.java:100-101` | CWE-22 | Đúng | `id` từ request được dùng để tạo tên file; kiểm tra `queryString` có thể bị bypass bằng URL encoding. |
| 12 | `challenges/challenge5/Assignment5.java:45-49` | CWE-89 | Đúng | Trùng luồng SQLi với #1; dữ liệu request chảy vào SQL được dựng thủ công. |
| 13 | `sqlinjection/advanced/SqlInjectionAdvancedBlindArticle.java:32` | CWE-89 | Đúng | `id` từ request được nối trực tiếp vào câu SQL. |
| 14 | `sqlinjection/advanced/SqlInjectionChallenge.java:59` | CWE-89 | Đúng | Trùng luồng SQLi với #2; `username` chảy vào SQL. |
| 15 | `sqlinjection/mitigation/Servers.java:51-53` | CWE-89 | Đúng | `column` từ request được nối vào `ORDER BY`. |
| 16 | `jwt/claimmisuse/JWTHeaderJKUEndpoint.java:57` | CWE-918 | Đúng | `jku` lấy từ JWT được dùng làm URL host trong `JwkProviderBuilder`. |
| 17 | `.github/workflows/release.yml:41-44` | CWE-78 | Đúng | `${{ github.ref }}` được nội suy trực tiếp vào `run:`; ref có thể chứa dữ liệu không tin cậy. |
| 18 | `src/main/resources/lessons/clientsidefiltering/html/ClientSideFiltering.html:103` | CWE-319 | Báo nhầm | Link `http://www.samsung.com` là tài nguyên công khai, không có dữ liệu nhạy cảm hoặc giao dịch bảo mật. |
| 19 | `hijacksession/HijackSessionAssignment.java:73` | CWE-1004 | Đúng | Cookie được tạo nhưng không gọi `setHttpOnly(true)`. |
| 20 | `jwt/JWTVotesEndpoint.java:121` | CWE-1004 | Đúng | Cookie `access_token` được tạo nhưng không đặt `HttpOnly`. |

## 3. Nhận xét

- Phần lớn top-20 là cảnh báo SQLi (`CWE-89`) và đều có luồng dữ liệu request → SQL rõ ràng.
- Hai cảnh báo XXE cùng một hàm là báo nhầm theo ngữ cảnh: custom `EntityResolver` đã giới hạn nguồn fetch và số entity.
- Cảnh báo HTTP link là báo nhầm ở mức nghiệp vụ: link công khai không truyền dữ liệu nhạy cảm.
- Tỷ lệ báo nhầm trong top-20 là **3/20 (15%)**; cần xem xét thêm các cảnh báo ngoài top-20 để đánh giá độ phủ và mức nhiễu.

## 4. Trạng thái seed 43/44

Seed 43/44 đã chạy trên Kaggle với cùng cấu hình seed 42:

- Seed 43: ngưỡng val `0.40`, test P/R/F1 `0.3616 / 0.8509 / 0.5075`, ROC-AUC `0.6231`, PR-AUC `0.4197`.
- Seed 44: ngưỡng val `0.07`, test P/R/F1 `0.3987 / 0.9364 / 0.5593`, ROC-AUC `0.7428`, PR-AUC `0.5978`.
- Trung bình ± độ lệch chuẩn mẫu (`ddof=1`, 3 seed): P `0.4052 ± 0.0471`, R `0.8597 ± 0.0727`, F1 `0.5483 ± 0.0366`, ROC-AUC `0.7002 ± 0.0669`, PR-AUC `0.5404 ± 0.1046`.

Máy local ban đầu không có PyTorch/GPU/checkpoint nên không chạy được; Kaggle đã hoàn tất hai seed này.

## 5. Quét model trên Kaggle — Top-20 cảnh báo điểm cao nhất

Kết quả quét model được chạy trên Kaggle với checkpoint Java:

```text
/kaggle/input/datasets/bangxinchao05/sic-python-parquet/sic-e6/sic-e6/ckpt/java
```

- Số file quét: **80**
- Tổng số hàm: **267**
- Tổng cảnh báo model: **181**; nguồn: `model` (`Semgrep` không trả cảnh báo trong lần quét này)
- Thời gian: parse `38 ms`, Semgrep `3666 ms`, model CPU `47885 ms` (~`179.3 ms/hàm`)
- Top-20 được kiểm tra theo điểm model giảm dần; model không cung cấp CWE nên bảng dưới ghi `N/A`.

| # | Hàm / dòng | Điểm | Kết luận | Lý do |
|---:|---|---:|---|---|
| 1 | `PluginMessages.refreshProperties:29-54` | 0.8151 | Báo nhầm | Đọc resource classpath theo basename đã loại path prefix; không thấy luồng dữ liệu đầu vào không tin cậy. |
| 2 | `UserService.loadUserByUsername:31-42` | 0.8117 | Báo nhầm | Repository lookup theo username; không có SQL dựng thủ công hoặc sink nguy hiểm. |
| 3 | `AsciiDoctorTemplateResolver.getInputStream:88-101` | 0.8082 | Báo nhầm | `templateName` là resource name nội bộ của template resolver; chỉ đọc classpath resource. |
| 4 | `VulnerableTaskHolder.readObject:46-77` | 0.8047 | Đúng | `readObject` nhận object deserialized và gọi `Runtime.exec(taskAction)` khi thỏa điều kiện prefix/độ dài. |
| 5 | `LessonResourceScanner.<init>:25-41` | 0.8031 | Báo nhầm | Chỉ quét resource pattern và gom tên lesson; không có sink bảo mật. |
| 6 | `LessonMenuService.showLeftNav:45-85` | 0.7918 | Báo nhầm | Duyệt lesson/category và đọc progress; không thấy taint dẫn tới sink nguy hiểm. |
| 7 | `LessonProgressService.lessonOverview:35-51` | 0.7885 | Báo nhầm | Đọc progress theo lesson/user; không dựng SQL, command hoặc file path. |
| 8 | `UserInterceptor.postHandle:27-49` | 0.7857 | Báo nhầm | Chỉ ghi username/client-id vào model của view. |
| 9 | `UserService.addUser:44-55` | 0.7826 | Cần ngữ cảnh | Dùng username nối vào `CREATE SCHEMA`; registration có validation, nhưng OAuth gọi trực tiếp `addUser` mà không qua validation đó. |
| 10 | `LessonTemplateResolver.loadAndCache:59-71` | 0.7819 | Báo nhầm | Đọc template từ classpath rồi cache byte array; không thấy path traversal ngoài classpath. |
| 11 | `UserProgress.getLessonProgress:50-61` | 0.7817 | Báo nhầm | Chỉ tìm/khởi tạo progress trong danh sách nội bộ. |
| 12 | `AsciiDoctorTemplateResolver.determineLanguage:130-150` | 0.7702 | Báo nhầm | Chỉ đọc locale/session hoặc `Accept-Language`, sau đó lấy 2 ký tự làm language. |
| 13 | `LabelPlaceholders.address:51-61` | 0.7661 | Báo nhầm | Parse URI và trả host/port; lỗi parse được trả lại nguyên chuỗi. |
| 14 | `CourseConfiguration.getMapping:170-198` | 0.7643 | Báo nhầm | Đọc annotation mapping bằng reflection; không có sink bảo mật. |
| 15 | `RestartLessonService.restartLesson:38-54` | 0.7632 | Báo nhầm | Endpoint reset lesson của user hiện tại; `flyway.clean` là hành vi được chủ đích, không thấy bypass quyền. |
| 16 | `CourseConfiguration.findDiff:104-112` | 0.7619 | Báo nhầm | Chỉ so chênh lệch danh sách assignment; không có sink nguy hiểm. |
| 17 | `LessonMenuItem.toString:82-88` | 0.7604 | Báo nhầm | Chỉ ghép tên/type thành chuỗi hiển thị. |
| 18 | `MailboxController.mail:37-53` | 0.7582 | Báo nhầm | Đọc mailbox theo username đã xác thực; không thấy IDOR hoặc sink. |
| 19 | `UserService.resetPassword:94-100` | 0.7573 | Báo nhầm | Endpoint gọi hàm này chỉ cho admin; lưu plain-text là hành vi WebGoat có ghi chú chủ đích. |
| 20 | `AttackResult.<init>:42-57` | 0.7560 | Báo nhầm | Constructor gán/escape feedback và output; không thấy sink nguy hiểm. |

### Kết luận quét model

- Trong top-20 model: **1 cảnh báo đúng**, **1 cảnh báo cần ngữ cảnh**, **18 báo nhầm**.
- Cảnh báo đúng duy nhất là `VulnerableTaskHolder.readObject`, một sink `Runtime.exec` trong class intentionally insecure.
- Các cảnh báo còn lại chủ yếu là hàm đọc dữ liệu, dựng view/menu, reflection hoặc quản lý lesson; model chưa nắm được sink/taint và tạo nhiều FP.
- Kết quả này củng cố nhu cầu giữ human-in-the-loop: điểm model cao không đồng nghĩa CWE hoặc lỗ hổng thật; cần kiểm tra dòng/sink và ngữ cảnh gọi.
