# Hướng dẫn lấy `credentials.json` từ Google (Google Calendar API)

Hướng dẫn này giúp bạn thiết lập thông tin xác thực Google Calendar API để sử dụng ứng dụng **GCal Schedule Importer** trên **macOS** hoặc **Windows**.

---

## Bước 1: Truy cập Google Cloud Console

Mở trình duyệt và truy cập:
**https://console.cloud.google.com/**

Đăng nhập bằng tài khoản Google của bạn.

---

## Bước 2: Tạo Project mới

1. Nhấn vào **ô chọn project** ở góc trên bên trái (cạnh chữ "Google Cloud").
2. Nhấn **"New Project"** (Dự án mới).
3. Nhập tên project (ví dụ: `GCal Schedule Importer`).
4. Nhấn **"Create"** (Tạo).
5. Đợi vài giây, sau đó chọn project vừa tạo từ menu dropdown.

---

## Bước 3: Bật Google Calendar API

1. Ở thanh bên trái, vào **APIs & Services → Library** (hoặc tìm "API Library" trong thanh tìm kiếm).
2. Tìm **"Google Calendar API"**.
3. Nhấn vào nó, sau đó nhấn **"Enable"** (Bật).

---

## Bước 4: Cấu hình màn hình OAuth Consent

1. Vào **APIs & Services → OAuth consent screen**.
2. Chọn **"External"** làm loại người dùng (trừ khi bạn dùng Google Workspace), sau đó nhấn **"Create"**.
3. Điền các trường bắt buộc:
   - **App name** (Tên ứng dụng): `GCal Schedule Importer`
   - **User support email** (Email hỗ trợ): email của bạn
   - **Developer contact email** (Email liên hệ nhà phát triển): email của bạn
4. Nhấn **"Save and Continue"** (Lưu và Tiếp tục).
5. Ở trang **Scopes** (Phạm vi), nhấn **"Add or Remove Scopes"**, tìm `Google Calendar API` và chọn `…/auth/calendar` (quyền truy cập đầy đủ), sau đó nhấn **"Update"** → **"Save and Continue"**.
6. Ở trang **Test users** (Người dùng thử nghiệm), nhấn **"Add Users"**, nhập **địa chỉ Gmail của bạn**, sau đó nhấn **"Save and Continue"**.
7. Nhấn **"Back to Dashboard"** (Quay lại Bảng điều khiển).

---

## Bước 5: Tạo thông tin xác thực OAuth 2.0

1. Vào **APIs & Services → Credentials** (Thông tin xác thực).
2. Nhấn **"+ Create Credentials"** ở phía trên → chọn **"OAuth client ID"**.
3. Ở mục **Application type** (Loại ứng dụng), chọn **"Desktop app"**.
4. Đặt tên (ví dụ: `GCal Importer Desktop`).
5. Nhấn **"Create"** (Tạo).

---

## Bước 6: Tải `credentials.json`

1. Sau khi tạo xong, một hộp thoại sẽ hiện ra với Client ID và Client Secret.
2. Nhấn **"Download JSON"** (biểu tượng tải xuống ⬇️).
3. File tải về sẽ có tên dài như `client_secret_XXXX.json`.
4. **Đổi tên** file thành **`credentials.json`**.
5. **Di chuyển** file đến đúng vị trí tùy theo hệ điều hành (xem bên dưới).

---

## Bước 7: Đặt `credentials.json` cạnh ứng dụng

### 🍎 macOS

1. Mở **Finder** và tìm file **`GCal Schedule Importer.app`**.
2. Đặt `credentials.json` vào **cùng thư mục** chứa file `.app`.
   ```
   📁 Thư mục của bạn/
   ├── GCal Schedule Importer.app
   └── credentials.json          ← đặt ở đây
   ```

### 🪟 Windows

1. Mở **File Explorer** và tìm file **`GCal Schedule Importer.exe`**.
2. Đặt `credentials.json` vào **cùng thư mục** chứa file `.exe`.
   ```
   📁 Thư mục của bạn\
   ├── GCal Schedule Importer.exe
   └── credentials.json          ← đặt ở đây
   ```

---

## Bước 8: Chạy ứng dụng (Lần đầu tiên)

### 🍎 macOS

1. **Nhấp đúp** vào `GCal Schedule Importer.app` để mở.
2. Nếu macOS chặn ứng dụng với thông báo *"can't be opened because it is from an unidentified developer"* (không thể mở vì từ nhà phát triển không xác định):
   - Vào **System Settings → Privacy & Security** (Cài đặt hệ thống → Quyền riêng tư & Bảo mật).
   - Kéo xuống và nhấn **"Open Anyway"** (Vẫn mở) cạnh thông báo chặn.
   - Hoặc: **Nhấp chuột phải** vào ứng dụng → nhấn **"Open"** (Mở) → nhấn **"Open"** lần nữa trong hộp thoại.
3. Một **cửa sổ trình duyệt** sẽ mở ra yêu cầu bạn đăng nhập tài khoản Google.
4. Bạn có thể thấy cảnh báo: **"This app isn't verified"** (Ứng dụng này chưa được xác minh) — nhấn **"Advanced"** (Nâng cao) → **"Go to GCal Schedule Importer (unsafe)"**.
5. Cấp quyền truy cập lịch theo yêu cầu.
6. Xong! File `token.pickle` được lưu tự động — bạn **sẽ không cần đăng nhập lại** cho những lần sử dụng sau.

### 🪟 Windows

1. **Nhấp đúp** vào `GCal Schedule Importer.exe` để mở.
2. Nếu Windows hiện thông báo *"Windows protected your PC"* (Windows đã bảo vệ PC của bạn) — SmartScreen:
   - Nhấn **"More info"** (Thông tin thêm).
   - Nhấn **"Run anyway"** (Vẫn chạy).
3. Một **cửa sổ trình duyệt** sẽ mở ra yêu cầu bạn đăng nhập tài khoản Google.
4. Bạn có thể thấy cảnh báo: **"This app isn't verified"** (Ứng dụng này chưa được xác minh) — nhấn **"Advanced"** (Nâng cao) → **"Go to GCal Schedule Importer (unsafe)"**.
5. Cấp quyền truy cập lịch theo yêu cầu.
6. Xong! File `token.pickle` được lưu tự động — bạn **sẽ không cần đăng nhập lại** cho những lần sử dụng sau.

---

## Bước 9: Nhập lịch giảng dạy

Sau khi đăng nhập lần đầu, bạn chỉ cần:

1. **Nhấp đúp** vào ứng dụng để mở.
2. Nhấn **"Browse"** (Duyệt) để chọn file lịch (`.csv` hoặc `.xlsx`).
   - Hỗ trợ cả file CSV phân cách bằng dấu phẩy (`,`) và dấu chấm phẩy (`;`).
   - Hỗ trợ file mã hóa UTF-8, Windows-1252, hoặc Latin-1.
3. Nhấn **"Import"** (Nhập) — các sự kiện sẽ được thêm vào Google Calendar!

---

## Xử lý sự cố

| Lỗi | Cách khắc phục |
|-----|----------------|
| **"Access blocked: This app's request is invalid"** | Đảm bảo bạn đã thêm email của mình làm **test user** (người dùng thử nghiệm) ở Bước 4.6. Nếu không tìm thấy mục "Test users", hãy tìm tab **"Audience"** trên trang OAuth consent screen. Hoặc nhấn **"Publish App"** để bỏ hạn chế này hoàn toàn. |
| **"This app isn't verified" (cảnh báo trên trình duyệt)** | Đây là bình thường cho dự án cá nhân. Nhấn **"Advanced"** (Nâng cao) → **"Go to GCal Schedule Importer (unsafe)"** để tiếp tục. |
| **"File not found: credentials.json"** | Đảm bảo file có tên chính xác là `credentials.json` và nằm cùng thư mục với ứng dụng. Bạn cũng có thể dùng nút **"Browse credentials.json…"** trong ứng dụng để chọn file. |
| **"CSV is missing columns"** | Đảm bảo file CSV có đầy đủ các cột: `code`, `name`, `credits`, `group`, `room`, `periods`, `day`, `week_range`. Nếu xuất từ Excel, kiểm tra dấu phân cách là dấu phẩy (`,`) hoặc chấm phẩy (`;`). |
| **"utf-8 codec can't decode byte"** | Xuất lại file CSV từ Excel với mã hóa **UTF-8**. Hoặc ứng dụng sẽ tự phát hiện mã hóa — hãy đảm bảo bạn đang dùng phiên bản mới nhất. |
| **Token hết hạn** | Xóa file `token.pickle` (trong cùng thư mục với ứng dụng) rồi mở lại ứng dụng để xác thực lại. |
| **macOS: "App is damaged and can't be opened"** | Mở Terminal và chạy: `xattr -cr /đường/dẫn/đến/GCal\ Schedule\ Importer.app` |
| **Windows: Ứng dụng không mở được** | Đảm bảo giữ nguyên tất cả file trong thư mục `dist/` — không di chuyển riêng file `.exe`. |
