# App Giám sát kỳ thi thăng cấp Taekwondo

## Chạy trên Windows
1. Cài Python 3.10+.
2. Mở PowerShell tại thư mục đã giải nén.
3. `python -m pip install -r requirements.txt`
4. `python app.py`
5. Mở http://localhost:8000. Điện thoại cùng Wi-Fi mở http://IP-MAY-TINH:8000 (xem IPv4 bằng `ipconfig`, cho phép firewall mạng riêng nếu cần).

## Linux / VPS
Cài Python, venv và font: `sudo apt install python3-venv fonts-liberation`.
`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
`.venv/bin/python app.py`
Có thể đặt PORT và FONT_DIR qua biến môi trường. Font Times New Roman trên Windows hoặc Liberation Serif trên Linux. Không đóng gói font.
Đây là bản chạy thử nội bộ; khi đưa lên Internet cần dùng máy chủ production/reverse proxy HTTPS, giới hạn truy cập và xác thực giám sát. Không mở trực tiếp cổng 8000 công khai. Chưa có lưu lịch sử trên server hoặc tài khoản đăng nhập.

## Danh mục CLB
Sửa clubs.json (UTF-8), thêm các object có code, name, location. Mẫu chỉ có CLB trong ảnh cung cấp. Mã có thể nhập CLB 00026, 00026 hoặc 26. Tên và địa điểm sửa được.

## Quy trình
Nhập ngày, giờ bắt đầu, CLB, giám khảo và số lượng theo cấp. Đạt tính tự động. Mỗi trường hợp vắng/không đạt nhập một mã. Kế tiếp để nhập nhận xét và chữ ký PNG/JPEG/WebP. Chốt lấy giờ máy chủ theo Việt Nam. Xem trước là ảnh render trực tiếp từ chính PDF, nút tải xuống lấy đúng PDF đó. Khi sửa dữ liệu phải chốt lại. Biên bản dài có thể tự chuyển trang A4, không cắt nội dung.
Dữ liệu và chữ ký được xử lý trong bộ nhớ; PDF lưu trên thiết bị khi tải. Không lưu vào cơ sở dữ liệu. Không tải lại trang trong lúc nhập.
