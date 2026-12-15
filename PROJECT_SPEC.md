# AoE2:DE Tactical Companion — Đặc tả Kỹ thuật v1.0

## 1. Trọng tâm phiên bản v1.0
Xây dựng trợ lý chiến thuật thời gian thực kết hợp 3 yếu tố:
1. **Lý thuyết chuẩn AoE2:DE (4v4):** Lịch kinh tế 120 dân, quy tắc 2 nhà lên Đời 3, 4 nhịp tấn công, 4 kịch bản phòng thủ, chạy 35-40 Xe thồ phút 35 & đội hình Trash tàn cuộc.
2. **Nhận diện chuỗi phím thao tác thực tế (Input State Tracker):** Theo dõi tổ hợp phím xây dựng (`Q->Q/W/E/R/A`), quản lý TC (`Tab`/`H`), nâng cấp (`Ctrl+B/U`), xả quân (`Ctrl+A/S/D/V`) và gọi đồng đội (`Alt+F`) để biết người chơi đã làm đến bước nào và nhắc bước kế tiếp.
3. **Tối ưu công nghệ chuyên biệt theo Văn minh (Civ-Specific Engine):** Tự động điều chỉnh mốc nâng cấp và tài nguyên theo từng đế quốc (Spanish, Franks, Burgundians, Romans, Britons, Khmer, Mongols, Bohemians).

## 2. Giới hạn an toàn (Anti-Cheat)
- Chỉ đọc sự kiện bàn phím thụ động (`keyboard.hook`) và hiển thị HUD xuyên chuột (`WS_EX_TRANSPARENT`). Tuyệt đối không đọc RAM game và không gửi phím Macro.