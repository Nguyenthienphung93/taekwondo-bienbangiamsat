V3.2 - Quét màn hình trực tiếp (thử nghiệm)
Chạy app.py như cũ. Giữ clubs.json, logo.png, history/.
Chrome/Edge desktop: localhost hoặc HTTPS, cho phép chia sẻ tab/cửa sổ VTF.
Import kết quả > Quét màn hình trực tiếp > nhập tổng số võ sinh > chọn nguồn > bắt đầu.
Nên đặt 2 cửa sổ cạnh nhau; giữ nguyên tiêu đề bảng và đủ cột, giữ yên mỗi đoạn cho tới khi báo đã đọc, cuộn chồng 2-3 hàng. Không chia sẻ cả màn hình nếu có thông tin riêng tư. Không ghi âm, không lưu video. Khung hình được gửi tới máy chủ app để OCR.
Dừng quét > Kiểm tra kết quả. Sửa dấu ? và bỏ các dòng mâu thuẫn sau khi đối chiếu nguồn. Phân tích lại. Chỉ xác nhận khi đủ tổng, không còn dòng cần kiểm tra, kỳ thi kết thúc. Thanh tiến độ đếm SBD có mã VTF và cấp đai hợp lệ, không chứng minh điểm đúng. Có thể 100% nhưng vẫn cần kiểm tra.
Tesseract + numpy như V2.9; không cần OpenCV hay OBS. Website API giữ nguyên V3.1.
Thử nghiệm OCR ảnh mẫu giao diện giám sát: nhận diện 15 SBD, 7 cấp đai rõ; còn 8 cần kiểm tra. Chưa thử quyền chia sẻ màn hình trên Chrome thực tế. Không cam kết nhận diện hoàn toàn tự động.
