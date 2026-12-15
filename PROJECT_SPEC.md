# AoE2:DE Tactical Companion — Đặc tả Kỹ thuật & Kiến trúc Hệ thống (v1.5)

## 1. Mục tiêu Sản phẩm
Ứng dụng Desktop Overlay chạy trên Windows 10/11 hỗ trợ người chơi *Age of Empires II: Definitive Edition* (4v4 Ranked) theo dõi giáo án theo bản đồ, xem trước timeline, nhận diện chuỗi thao tác tay thực tế và nhắc nâng cấp công nghệ chuyên biệt theo từng nền văn minh.

## 2. Nguyên tắc An toàn Tuyệt đối (Anti-Cheat Compliance)
- **KHÔNG** đọc hoặc ghi bộ nhớ RAM của tiến trình `AoE2DE_s.exe`.
- **KHÔNG** gửi phím tắt tự động (Macro / Automation) vào game.
- Chỉ lắng nghe phím thụ động (`keyboard.hook`), hiển thị HUD xuyên chuột qua Windows API (`WS_EX_LAYERED | WS_EX_TRANSPARENT`) và đọc/ghi cấu hình cục bộ (`config.json`).

## 3. Kiến trúc Mã nguồn (`aoe2_companion.py`)
- **Hằng số thời gian:** `GAME_SPEED = 1.7` (quy đổi 1 giây thực = 1.7 giây trong game).
- **Cấu trúc dữ liệu chính:**
  - `MAP_STRATEGIES`: Từ điển giáo án phân tầng theo `[Bản đồ][Vị trí]` gồm `(game_sec, hud_text, voice_text)`; timeline được ghép thêm nhắc công nghệ kinh tế cốt lõi.
  - `CIV_PROFILES`: Từ điển 8 văn minh (`Tây Ban Nha`, `Franks`, `Burgundians`, `Romans`, `Britons`, `Khmer`, `Mongols`, `Bohemians`), mỗi mục gồm `passive` (nội tại) và `special_alerts` (mốc công nghệ theo thời gian).
  - `ENEMY_COUNTERS`: Gợi ý ngắn khắc chế 8 văn minh phổ biến và lựa chọn “Không xác định”.
  - `DEFENSE_SCENARIOS`: Danh sách 6 kịch bản phòng thủ & tàn cuộc lật nhanh bằng phím `F8`.
- **Các lớp (Classes) chính:**
  - `VoiceEngine`: Quét giọng SAPI5 bằng `pyttsx3`, bổ sung giọng Windows OneCore bằng `Windows.Media.SpeechSynthesis` qua PowerShell khi SAPI5 không có tiếng Việt; ưu tiên Vietnam / vi-VN / An. Một worker duy nhất xử lý hàng đợi `queue.Queue`, giọng và tốc độ 140–220 (mặc định 185).
  - `TacticalOverlay`: Cửa sổ HUD không viền, hỗ trợ bật/tắt xuyên chuột (`F7`), thu gọn 1 dòng (`F6`), kéo thả tự do, lưu tọa độ HUD, hiển thị gợi ý khắc chế, đếm Live EAPM (cửa sổ 60s) và máy trạng thái nhận diện chuỗi phím (`_on_key_event`); callback phím tắt chuyển cập nhật giao diện về luồng Tkinter qua `after`.
  - `LauncherApp` & `HotkeyDialog`: Giao diện chọn Bản đồ / Vị trí / Văn minh / Quân địch cùng cánh, xem trước timeline cuộn, chọn giọng/tốc độ đọc và nghe thử ngoại tuyến, bật tắt giọng nói và gán lại phím tắt.

## 4. Logic Chiến thuật & Ngoại lệ Cơ chế Game (Bắt buộc tuân thủ)
- **Ba bản đồ trọng tâm:**
  - **Đấu trường (Arena):** Bỏ qua Small Wall và quân Đời 2; không cần nâng Loom trước khi lên Đời 2. Đời 3: Pocket boom 3–4 TC lên 125 dân; Flank xây Chùa gom Di vật (Relics) hoặc dựng Lâu đài ép cổng.
  - **Rừng tối tăm (Black Forest):** Ngay `00:00` cắt dân dựng tường gỗ (`Q->Z`) khóa khe rừng giữa map; Đời 3 boom 4 TC lên 135 dân; phút 28+ cảnh giác Onager chặt rừng đánh bọc hậu.
  - **Du mục (Nomad):** Ngay `00:00` dựng TC gần gỗ/vàng và cắt 1 dân ra biển xây Bến cảng (`Q->S`) đẻ 4–6 Thuyền cá; bỏ qua Mill/Ruộng sớm ở Đời 1–2; Đời 3 dựng Lâu đài thủ nhà và xả quân đặc chủng.
- **Quy tắc công nghệ văn minh (Tránh nâng nhầm):**
  - **Tây Ban Nha (Spanish):** Lò rèn 0 Vàng; Conquistador và đơn vị thuốc súng **KHÔNG** hưởng sát thương/tầm bắn từ `Fletching / Bodkin Arrow / Bracer` — ưu tiên Giáp cung + Bloodlines + Husbandry + Ballistics.
  - **Franks:** Nâng cấp ruộng miễn phí (bỏ qua ở Mill) và **không có Bloodlines**; ưu tiên giáp ngựa + Chivalry.
  - **Britons:** Nhà chính rẻ -50% gỗ ở Đời 3; **không có Thumb Ring**; ưu tiên Bodkin Arrow + Yeomen.
  - **Burgundians:** Công nghệ kinh tế mở sớm hơn 1 đời (nâng Rìu gỗ ngay Đời 1, Cưa gỗ ngay Đời 2); nâng Cavalier ngay Đời 3.
  - **Romans & Khmer:** Bọ cạp (Scorpion) được hưởng hiệu ứng bắn đón của **Ballistics** ở Đại học.
  - **Mongols:** Thợ săn làm thịt nhanh +40% (lên Đời 2 ở 18–19 dân); ưu tiên Mangudai + Xe húc siêu tốc.
  - **Bohemians:** Ưu tiên tổ hợp khe hẹp Hussite Wagon + Houfnice + Halberdier.

## 5. Hệ thống Phím tắt & Cấu hình (`config.json`)
- `config.json` lưu toàn bộ phím tắt và `hud_pos` (`null` hoặc `[x, y]`). Cấu hình từ v1.3.1 được tự động bổ sung `hud_pos`; vị trí được ghi khi khóa HUD sau khi kéo hoặc khi đóng HUD.
- Cấu hình cũng lưu `voice_name` và `voice_rate` (140–220, mặc định 185); cấu hình cũ tự động nhận giá trị mặc định. Launcher quét SAPI5 và, khi chưa có giọng tiếng Việt, quét thêm Windows OneCore. Mọi tổng hợp giọng đọc đều chạy ngoại tuyến.
- Nút “Nghe thử” đọc câu “Chào bạn, trợ lý chiến thuật AoE2 đã sẵn sàng!”; thay đổi giọng/tốc độ được lưu cục bộ.
- Launcher hiển thị timeline `mm:ss - nội dung` theo Bản đồ / Vị trí / Văn minh. Timeline có nhắc Rìu gỗ + Cổ ngựa đầu Đời 2 (bỏ qua Cổ ngựa với Franks), Xe cút kít khoảng phút 14–15, và Cưa gỗ + Cày nặng đầu Đời 3.
- HUD hiển thị một dòng khắc chế theo lựa chọn Quân địch cùng cánh; dòng này nằm trong phần chi tiết và được ẩn khi thu gọn bằng `F6`.
- **Phím điều khiển HUD (cố định hoặc tùy chỉnh trong `config.json`):**
  - `F6`: Thu gọn / Mở rộng bảng HUD.
  - `F7`: Mở khóa kéo thả vị trí / Khóa xuyên chuột.
  - `F8`: Lật nhanh kịch bản thủ nhà / khắc chế.
  - `F9`: Chạy / Tạm dừng đồng hồ trận đấu.
  - `Ctrl + F9`: Reset đồng hồ và bộ đếm thao tác về `00:00`.
- **Phím theo dõi thao tác tay (Grid chuẩn, đổi được qua nút Cài đặt phím tắt):**
  - Quản lý TC: `Tab`, `H` (cảnh báo nếu > 28s không bấm trước phút 30).
  - Xây kinh tế (`Q` + phím): `Q->Q` (Nhà E), `Q->E` (Nhà gỗ), `Q->W` (Mill), `Q->A` (Ruộng), `Q->R` (Mỏ Vàng/Đá), `Q->S` (Bến cảng - Nomad), `Q->Z` (Tường gỗ - Black Forest).
  - Xây & chọn nhà quân: `W->Q` / `Ctrl+A` (Nhà lính), `W->W` / `Ctrl+S` (Nhà cung), `W->E` / `Ctrl+D` (Chuồng ngựa), `W->R` / `Ctrl+F` (Xưởng công thành), `Ctrl+B` (Lò rèn — cảnh báo nếu quá 90s sau khi có nhà quân mà chưa bấm).
  - Báo giao tranh: `Alt+F` (tự động chuyển kịch bản thủ nhà theo mốc thời gian và nhắc `Tab -> Shift+Q`).

## 6. Môi trường Phát triển & Đóng gói
- **Thư mục dự án:** `D:\game\AGE2` (Repo: `huytks/AGE2`).
- **Môi trường Python:** `.\.venv\Scripts\python.exe` (Thư viện: `keyboard`, `pyttsx3`, `pyinstaller`).
- **Lệnh xuất file chạy độc lập (`.exe`):**
  ```powershell
  .\.venv\Scripts\pyinstaller.exe --noconsole --onefile --uac-admin --name "AoE2_Companion" aoe2_companion.py
  ```

## 7. Changelog
- **v1.5:** Quét giọng SAPI5 và Windows OneCore qua PowerShell khi SAPI5 thiếu tiếng Việt; tự ưu tiên Vietnam / vi-VN / An; thêm chọn giọng, chỉnh tốc độ 140–220, nghe thử và lưu `voice_name` / `voice_rate`. Tổng hợp OneCore xuất WAV tạm và phát trên worker hàng đợi duy nhất, không dùng mạng.
- **v1.4:** Lưu/khôi phục tọa độ HUD trong `config.json` (tương thích cấu hình cũ); thêm timeline xem trước cuộn cho bản đồ/vị trí/văn minh; ghép nhắc công nghệ kinh tế cốt lõi vào timeline; thêm lựa chọn quân địch và gợi ý khắc chế trên HUD, tự ẩn khi F6 thu gọn. Giữ nguyên Anti-Cheat và các phím HUD.
- **Bugfix v1.3.1:** Chuyển callback F6–F9/Ctrl+F9 về luồng Tkinter bằng `after`; khai báo prototype Win32 an toàn cho HWND 64-bit; xác thực modifier bằng cả trạng thái hook và `keyboard.is_pressed`; tuần tự hóa giọng nói qua một worker và `queue.Queue`. Giữ nguyên tính năng v1.3 và nguyên tắc Anti-Cheat.