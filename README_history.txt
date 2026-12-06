V2.4 — Lịch sử biên bản (72 giờ)
1. Chép đè app.py, index.html; giữ clubs.json và logo.png.
2. Khởi động lại python app.py. PowerShell hiển thị mã truy cập lịch sử.
3. Chốt kết quả sẽ lưu PDF vào history/history.db trước khi báo thành công.
4. Lịch sử biên bản: nhập mã truy cập, chọn đơn vị, tìm mã CLB/tên CLB/giám sát.
5. Mã tự tạo lưu trong history/access.key; không đưa thư mục history lên GitHub.
6. VPS: dùng HTTPS, lưu HISTORY_DIR ngoài thư mục triển khai để không mất khi cập nhật; có thể đặt HISTORY_ACCESS_KEY (tối thiểu 12 ký tự, nên dùng chuỗi ngẫu nhiên dài) trong biến môi trường dịch vụ. Mã dùng chung cho người được phép xem toàn bộ lịch sử, không phải phân quyền theo đơn vị. Không công khai mã.
7. Dữ liệu hết hạn sau 72 giờ từ lúc chốt; dọn mỗi phút khi app chạy và khi khởi động lại. Mỗi lần chốt tạo một bản riêng.
