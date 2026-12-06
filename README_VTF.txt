V3.1 - Import Website (Read Only)
Chép app.py và index.html vào thư mục App. Giữ ocr_import.py, clubs.json, logo.png, history.
Giao diện Website chỉ cần mã điểm thi, không còn ô Response JSON.
Cấu hình một lần khi có thông tin kết nối được VTF cấp phép:
PowerShell:
$env:VTF_API_URL='https://PROJECT.supabase.co'
$env:VTF_API_KEY='KEY_DUOC_CAP_PHEP'
# Nếu VTF yêu cầu token riêng:
# $env:VTF_ACCESS_TOKEN='TOKEN_DUOC_CAP_PHEP'
python app.py
Không dùng service_role/admin key, không gửi key/token qua chat, không commit GitHub.
Bản thử nghiệm kết nối trực tiếp chỉ hoạt động localhost. Cần phân quyền theo kỳ thi trước khi đưa lên VPS công khai.
Chưa xác minh API thực tế. BAI_QUYEN/QUYEN và điều kiện đủ điểm các cấp chưa được xác minh đầy đủ; các trường hợp không chắc chắn cần kiểm tra. Chỉ tính vắng sau khi xác nhận kết thúc kỳ thi. Hai chế độ hình ảnh và copy dữ liệu giữ nguyên.
