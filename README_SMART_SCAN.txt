APP GIÁM SÁT V3.3 - SMART SCAN (THỬ NGHIỆM)

1. Giải nén ZIP. Chép app.py, index.html, ocr_import.py vào thư mục App hiện tại. Giữ nguyên clubs.json, logo.png, history.
2. Mở Chrome: chrome://extensions/ . Bật Chế độ nhà phát triển (Developer mode), chọn Tải tiện ích đã giải nén (Load unpacked), chọn thư mục SmartScan_Chrome trong bản ZIP đã giải nén. Không chọn file ZIP trực tiếp.
3. Khởi động lại App. Mở đúng một tab http://localhost:8000 hoặc http://127.0.0.1:8000, chọn đơn vị rồi Tiếp tục. Ctrl+F5 nếu cần.
4. Mở hoặc tải lại tab https://tkdvnhoivien.netlify.app/#/thi-cap . Đăng nhập hợp lệ và mở bảng Tổng cộng của kỳ thi được phân công. NTP Smart Scan hiện góc dưới phải. Nhập tổng võ sinh đúng như trên VTF, bấm Bắt đầu. Nếu chưa đủ số lượng, cuộn bảng xuống; không cần đổi tab để xem tiến độ.
5. Khi đủ tổng và không còn lỗi, bấm Dừng, rồi Chuyển App. App hỏi xác nhận nhận dữ liệu, phân tích và hiện bảng xem trước. Kiểm tra kết quả, xác nhận kỳ thi đã kết thúc rồi Xác nhận Import. Không tự chốt PDF.
6. Nếu điểm thay đổi trong lúc quét, bấm Xóa rồi quét lại sau khi kết thúc kỳ thi. Không tự chọn điểm mâu thuẫn. Không có API key, không đọc token, không gửi dữ liệu tới máy chủ ngoài App địa phương. Tiện ích chỉ đọc DOM trang VTF đang mở. Không cần OCR cho Smart Scan.
7. Bản thử nghiệm chỉ hỗ trợ chuyển dữ liệu tới localhost hoặc 127.0.0.1 cổng 8000. Không hỗ trợ VPS công khai hoặc điện thoại ở bản này. Cần kiểm thử bảng thực tế; nếu không nhận dạng được bảng HTML hoặc cột điểm, gửi ảnh giao diện và thông báo lỗi (không gửi thông tin đăng nhập).
