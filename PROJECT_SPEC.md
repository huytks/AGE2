# AoE2:DE Tactical Companion — Đặc tả Kỹ thuật v1.1

## 1. Trọng tâm phiên bản v1.1
Xây dựng trợ lý chiến thuật thời gian thực kết hợp 3 yếu tố:
1. **Lý thuyết chuẩn AoE2:DE (4v4):** Lịch kinh tế 120 dân, quy tắc 2 nhà lên Đời 3, 4 nhịp tấn công, 4 kịch bản phòng thủ, chạy 35-40 Xe thồ phút 35 & đội hình Trash tàn cuộc.
2. **Nhận diện chuỗi phím thao tác thực tế (Input State Tracker):** Theo dõi tổ hợp xây dựng nhà dân (`Q->Q/W/E/R/A`) và nhà quân (`W->Q/W/E/R`); phím chọn nhanh `Ctrl+A` Nhà lính, `Ctrl+S` Nhà cung, `Ctrl+D` Chuồng ngựa, `Ctrl+F` Xưởng công thành, `Ctrl+B` Lò rèn; quản lý TC (`Tab`/`H`), nâng cấp (`Ctrl+B/U`), xả quân (`Ctrl+A/S/D/V`) và gọi đồng đội (`Alt+F`) để biết người chơi đã làm đến bước nào và nhắc bước kế tiếp.
3. **Tối ưu công nghệ chuyên biệt theo Văn minh (Civ-Specific Engine):** Tự động điều chỉnh mốc nâng cấp và tài nguyên theo từng đế quốc (Spanish, Franks, Burgundians, Romans, Britons, Khmer, Mongols, Bohemians).

## 2. Giới hạn an toàn (Anti-Cheat)
- Chỉ đọc sự kiện bàn phím thụ động (`keyboard.hook`) và hiển thị HUD xuyên chuột (`WS_EX_TRANSPARENT`). Tuyệt đối không đọc RAM game và không gửi phím Macro.

## 3. Tính năng bổ sung v1.1
- Khi nhận diện xây hoặc chọn Nhà lính, Nhà cung, Chuồng ngựa, Xưởng công thành hoặc Lò rèn, cập nhật phản hồi HUD và phát gợi ý nâng cấp ngắn: ngựa ưu tiên Giáp và Bloodlines; cung ưu tiên Fletching rồi Bodkin Arrow; Xưởng công thành nhắc Ballistics.
- Tùy chỉnh gợi ý theo văn minh: Franks bỏ qua Bloodlines; Britons bỏ qua Thumb Ring và được nhắc Yeomen; Tây Ban Nha được nhắc Lò rèn không tốn Vàng; Romans và Khmer được nhắc Bọ cạp cùng Ballistics.
- Ghi nhận thời điểm thao tác nhà quân đầu tiên. Nếu sau 90 giây theo dõi trận đấu chưa ghi nhận chọn Lò rèn (`Ctrl+B`), hiển thị cảnh báo nâng Giáp/Công.
- Khi nhận diện `Alt+F`, chọn kịch bản phòng thủ theo thời gian trận hiện tại và nhắc giữ nhịp dân (`Tab -> Shift+Q`); không tự gửi tổ hợp phím.
- Giữ nguyên các phím tắt HUD `F6`, `F7`, `F8`, `F9` và `Ctrl+F9`.