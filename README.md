# 🧩 Xếp Hình Trượt Tuổi Thơ (Windows & Android)

Ứng dụng tái hiện món đồ chơi **bảng xếp hình trượt bằng nhựa** gắn liền với tuổi thơ thế hệ 8x, 9x tại Việt Nam — đặc trưng với **lưới 3×5 mảnh ghép (15 ô)** kèm **1 ô trống phụ nhô lên ở góc trên bên trái**, cho phép hoàn thiện trọn vẹn 100% bức tranh mà không bị khuyết góc.

Dự án bao gồm cả **2 phiên bản**:
- 💻 **Bản Windows Desktop (`Python` + `PySide6`)**: Giao diện khung nhựa 3D sắc nét, hoạt ảnh trượt 60 FPS, đóng gói thành 1 file `.exe` độc lập.
- 📱 **Bản Điện thoại Android (`Java` + `HTML5 Canvas/WebAudio`)**: Tối ưu cho màn hình cảm ứng (chạm & vuốt mảnh ghép, chụm 2 ngón cắt ảnh, rung phản hồi Haptic, chọn ảnh từ Thư viện máy), đóng gói thành file `.apk` siêu nhẹ (`~700 KB`).

---

## ✨ Tính năng nổi bật

- **Cơ chế xáo bài chuẩn vật lý:** Mô phỏng các bước trượt hợp lệ từ trạng thái hoàn chỉnh (đẩy mảnh `(0,0)` lên ô phụ `(-1,0)`), đảm bảo **100% ván chơi đều có lời giải**.
- **Đổi ảnh tùy ý cực nhanh:**
  - *Trên Windows:* Chọn tệp ảnh (`Ctrl + O`), **Kéo & Thả** ảnh vào cửa sổ, hoặc **`Ctrl + V`** dán trực tiếp ảnh chụp màn hình.
  - *Trên Android:* Mở trình chọn ảnh gốc của điện thoại (tự động thu gọn ảnh camera độ phân giải cao, lưu lại ảnh đã chọn cho những lần mở sau).
- **Căn chỉnh & Cắt ảnh trực quan (`✂️ Cắt ảnh`):** Khóa đúng tỷ lệ lưới (`3:5`, `3:3`, `3:4`, `4:5`, `4:6`) để ảnh không bao giờ bị méo; hỗ trợ kéo chọn vùng, thu phóng và xoay `90°`.
- **Tiện ích hỗ trợ:**
  - Trượt đơn lẻ 1 ô hoặc **trượt cả cụm nhiều ô** cùng hàng/cột.
  - Hoàn tác bước đi (`Ctrl + Z`), xáo ván mới (`F2`), hiện số thứ tự gợi ý (`123`).
  - Nhấn giữ `Space` hoặc chạm giữ vào **ảnh mẫu góc phải** để soi nhanh tranh gốc.
  - 4 chủ đề màu khung nhựa (*Kem Cổ Điển*, *Xanh Tuổi Thơ*, *Hồng Kỷ Niệm*, *Tối Hiện Đại*) & lưu kỷ lục theo từng cỡ lưới.

---

## 🚀 Hướng dẫn chạy & Đóng gói

### 1. Phiên bản Windows
Yêu cầu `Python 3.10+`:
```bash
pip install -r requirements.txt
python main.py
```

Chạy bộ kiểm thử tự động:
```bash
pytest test_puzzle.py -v
```

Đóng gói ra file `dist/XepHinhTuoiTho.exe`:
```bat
build_exe.bat
```

### 2. Phiên bản Android (`.apk`)
Mã nguồn nằm trong thư mục `android_app/`. Để biên dịch và ký số ra file `dist/XepHinhTuoiTho.apk` (sử dụng JDK 17 & Android SDK Build-Tools 34):
```bat
build_apk.bat
```

---

## 📂 Cấu trúc thư mục

```text
AppXepHinh/
├── main.py               # Cửa sổ chính ứng dụng Windows
├── board_widget.py       # Vẽ khung nhựa 3D, ô phụ (-1,0) & hoạt ảnh 60fps
├── puzzle_logic.py       # Thuật toán bàn cờ, trượt đa ô, hoàn tác & xáo bài
├── crop_dialog.py        # Hộp thoại căn cắt và xoay ảnh theo tỷ lệ lưới
├── default_art.py        # Kho tranh mặc định độ phân giải cao
├── sound_fx.py           # Tạo âm thanh tiếng nhựa trượt & nhạc chiến thắng
├── test_puzzle.py        # Kiểm thử tự động tính giải được & giao diện
├── assets/               # Ảnh mẫu gốc đi kèm
└── android_app/          # Mã nguồn ứng dụng Android & script đóng gói APK
    ├── build_apk.py
    └── src/main/
        ├── AndroidManifest.xml
        ├── assets/       # Giao diện cảm ứng HTML5 Canvas & tranh mẫu
        ├── java/         # MainActivity.java (cầu nối thư viện ảnh & rung Haptic)
        └── res/          # Biểu tượng ứng dụng (mdpi -> xxxhdpi) & chuỗi ký tự
```
