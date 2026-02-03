# Video Downloader

Chương trình tải video từ YouTube và TikTok từ link. Đối với video TikTok bị hạn chế, chương trình sẽ tự động thử tải từ taivideo.vn (bao gồm cả video và thumbnail).

## Cài đặt

1. Đảm bảo Python 3.11+ đã được cài đặt.
2. Cài đặt FFmpeg (cần thiết cho việc merge video/audio):
   ```
   winget install ffmpeg
   ```
3. Tạo môi trường ảo và cài đặt dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

## Tạo file exe (tùy chọn)

Để tạo file exe độc lập (Windows):

Gợi ý nhanh:
```
pip install pyinstaller
python -m playwright install chromium  # chỉ dùng nếu bạn cần playwright để tải TikTok
pyinstaller --onefile --name downvideo main.py
```
File exe sẽ ở `dist\downvideo.exe`.

Script build tiện lợi (tự động cài dependency và tải Playwright):
- `build_exe.bat` — cho Command Prompt / PowerShell (Windows)
- `build_exe.ps1` — cho PowerShell

Chạy `build_exe.bat` hoặc `.uild_exe.ps1` để thực hiện toàn bộ quá trình.

Lưu ý quan trọng:
- Playwright cần tải browser runtime (ví dụ: Chromium). Lệnh `python -m playwright install chromium` phải chạy trên máy mà bạn chuẩn bị đóng gói hoặc trên máy đích nếu bạn phân phối file exe mà không muốn nhúng browser runtime.
- Một số extractor (ví dụ: TikTok với Playwright) không hoạt động mà không có browser runtime.
- Nếu bạn muốn đính kèm thêm tài nguyên (files, folder), dùng PyInstaller `--add-data "src;dest"` hoặc sửa `main.spec` để tuỳ chỉnh.

Kiểm tra exe:
1. Sau khi build, chạy `dist\downvideo.exe` (hoặc từ CMD/PowerShell). Nếu dùng tính năng TikTok Playwright, hãy đảm bảo đã cài browser bằng `python -m playwright install chromium` nếu cần.
2. Nếu gặp lỗi thiếu module, chạy `pip install -r requirements.txt` trước khi build và kiểm tra output của PyInstaller để biết module nào bị bỏ sót.

Muốn mình thêm một target build (ví dụ: sử dụng `auto-py-to-exe` GUI hoặc thêm icon vào exe)?

## Sử dụng

### Giao diện đồ họa (GUI)
Chạy script mà không có tham số để mở giao diện:
```
python main.py
```
- Nhập danh sách link cách nhau bằng dấu chấm phẩy (;)
- Chọn thư mục output bằng nút "Chọn thư mục"
- Nhấn "Bắt đầu tải" để tải video

### Dòng lệnh (CLI)
Chạy script với tham số:
```
python main.py "<danh sách URL cách nhau bằng ;>" "<thư mục output>"
```
hoặc với exe:
```
main.exe "<danh sách URL cách nhau bằng ;>" "<thư mục output>"
```
Ví dụ:
```
python main.py "https://www.youtube.com/watch?v=VIDEO1;https://www.tiktok.com/@user/video/VIDEO2" "C:\Videos"
```

Video sẽ được tải vào thư mục chỉ định với tên file là tiêu đề video + timestamp để tránh ghi đè. Đối với video TikTok chỉ có audio, chương trình sẽ tải video đầy đủ từ taivideo.vn cùng với thumbnail.

## Lưu ý

- Chương trình tải format tốt nhất có sẵn.
- Đảm bảo URL hợp lệ và video công khai.
- GUI sử dụng Tkinter, có sẵn với Python.