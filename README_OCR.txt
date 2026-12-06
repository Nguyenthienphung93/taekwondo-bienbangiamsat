APP GIÁM SÁT V2.9 – IMPORT HÌNH ẢNH (thử nghiệm)

1. Chép app.py, index.html, ocr_import.py cùng cấp. Giữ nguyên clubs.json, logo.png, history/.
2. Cài Tesseract OCR (Windows: bản cài đặt Tesseract của UB Mannheim, thư mục mặc định C:\Program Files\Tesseract-OCR). Cần dữ liệu ngôn ngữ eng.
   Ubuntu/Debian: sudo apt install tesseract-ocr tesseract-ocr-eng
3. Cài numpy vào đúng môi trường Python đang chạy app:
   python -m pip install numpy
   Các thư viện cũ PyMuPDF, ReportLab, Pillow vẫn cần giữ nguyên.
4. Nếu cài Tesseract ở thư mục khác, thêm vào PATH hoặc đặt biến môi trường TESSERACT_CMD tới tesseract.exe.
5. Khởi động lại app.py, Ctrl+F5 trình duyệt.
6. Import kết quả > Hình ảnh > chọn 1–20 ảnh > Đọc ảnh.
   Chụp đủ tiêu đề và 10 cột, không cuộn ngang; ưu tiên ảnh rõ, không vẽ khung đỏ lên điểm.
   Các ảnh được xử lý trên máy chủ, không gửi tới dịch vụ AI bên ngoài.
   Kiểm tra danh sách đầy đủ, sửa dấu ? và dữ liệu đọc sai ngay trong ô dữ liệu tab-separated, giữ nguyên các cột trống. Bấm Phân tích dữ liệu lại.
   Nếu trùng SBD/mã VTF mà điểm khác, sửa dữ liệu theo kết quả đã xác minh trước khi phân tích lại.
   Trống tất cả điểm = vắng dự kiến; cần xác nhận kỳ thi đã kết thúc.
   Bài quyền 30 = không đạt; chưa có bài quyền hoặc chưa đủ thông tin = đang thi/cần kiểm tra.
   Chỉ xác nhận import khi danh sách đầy đủ, không còn dòng cần kiểm tra.
   Website vẫn chưa tích hợp API.

OCR là bản thử nghiệm: ảnh bị cắt, bảng có bố cục khác, hoặc nhận diện sai số có thể cần sửa thủ công. Không dùng kết quả OCR chưa đối chiếu để chốt biên bản.
