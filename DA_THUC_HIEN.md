# Da thuc hien

- Bo sung Khmer vao `CIV_PROFILES` voi loi the kinh te va cac nhac nho len Doi 3, su dung Voi Ballista va Hussar.
- Bo sung Mongols (Mong Co) voi loi the tho san nhanh hon 40%, moc len Doi 2 o 18-19 dan, va goi y Mangudai ket hop Xe huc toc do cao.
- Bo sung Bohemians voi loi the cong nghe va goi y Hussite Wagon, Houfnice, Halberdier.
- Cap nhat danh sach van minh trong `PROJECT_SPEC.md`.
- Giu nguyen cac phim tat F6-F9/Ctrl+F9 va khong them ket noi mang.
- Kiem tra cu phap Python, cau truc va thu tu canh bao cua cac ho so moi; xac nhan cac phim tat hien co khong thay doi.
- `git diff --check` khong phat hien loi khoang trang.

## v1.1

- Nhan dien chuoi phim dat nha quan `W->Q/W/E/R` va phim chon nhanh `Ctrl+A/S/D/F/B`; cap nhat HUD va phat goi y nang cap theo loai nha quan.
- Them goi y cong nghe rieng cho Franks, Britons, Tay Ban Nha, Romans va Khmer.
- Canh bao tren HUD neu qua 90 giay theo doi sau lan dat nha quan dau tien ma chua chon Lo ren.
- Nhan dien `Alt+F`, chon kich ban phong thu theo thoi gian tran va nhac giu nhip dan `Tab -> Shift+Q`.
- Cap nhat giao dien va `PROJECT_SPEC.md` len v1.1; giu nguyen phim tat HUD va nguyen tac Anti-Cheat.
- Kiem thu mo phong cac to hop xay/chon nha, goi y theo van minh, moc canh bao 90 giay, `Alt+F`, chuoi `Q->Q`; Pylance khong bao loi cu phap/diagnostic.

## v1.2

- Them Combobox chon Arena, Black Forest va Nomad, cung giao an/loi nhac rieng theo ban do va nhanh Pocket/Flank tren Arena.
- Hien thi ban do, vi tri va van minh tren tieu de HUD; nang nhan ban launcher/HUD va `PROJECT_SPEC.md` len v1.2.
- Kiem thu timeline map va nhanh Arena, xac nhan khong thay doi phim tat HUD va nguyen tac Anti-Cheat.

## v1.3

- Them tao mac dinh, doc/ghi va kiem tra `config.json`; bo qua file cau hinh ca nhan bang `.gitignore`.
- Them `HotkeyDialog` ghi phim qua `keyboard.read_hotkey`, cho phep cau hinh TC, xay nha kinh te/nha quan, chon nha quan va phim HUD.
- Chuyen nhan dien chuoi phim, TC va phim HUD sang doc gia tri config; tam dung listener khi mo dialog va dang ky lai sau khi dong.
- Them nhan dien `Q->S` dem Ben cang Nomad va `Q->Z` xac nhan tuong go Black Forest trong 3 phut dau.
- Sua goi y Tay Ban Nha: Conquistador/linh thuoc sung khong huong sat thuong/tam ban tu nang cap cung; uu tien giap, Bloodlines, Husbandry va Ballistics.
- Kiem thu tao/doc/ghi config, phim tuy chinh, hai chuoi ban do va goi y Tay Ban Nha; Pylance khong bao loi cu phap/diagnostic.

## Bugfix v1.3.1

- Chuyen handler F6-F9/Ctrl+F9 sang callback Tkinter qua `after(0, ...)`.
- Khai bao prototype Win32 co `HWND` cho API doi style cua HUD.
- Bo sung kiem tra modifier bang `keyboard.is_pressed` ket hop trang thai hook.
- Chuyen phat am sang mot worker va `queue.Queue` de doc thong bao noi tiep nhau.
- Giu nguyen tinh nang v1.3 va nguyen tac Anti-Cheat.

## v1.4

- Them `hud_pos` vao `config.json`, tu dong tuong thich config v1.3.1 cu va luu vi tri khi khoa/ dong HUD.
- Them khung xem truoc timeline cuon theo ban do, vi tri, van minh; danh sach dung chung timeline cua HUD.
- Them nhac Riu go + Co ngua dau Doi 2 (bo qua Co ngua voi Franks), Xe cut kit phut 14-15, va Cua go + Cay nang dau Doi 3.
- Them combobox quan dich cung canh va dong goi y khac che tren HUD; dong nay an khi F6 thu gon.
- Cap nhat `PROJECT_SPEC.md` len v1.4; giu nguyen phim F6-F9/Ctrl+F9 va nguyen tac Anti-Cheat.

## v1.5

- Quet giong SAPI5 bang `pyttsx3`; neu khong co giong tieng Viet, lay them giong Windows OneCore bang `Windows.Media.SpeechSynthesis` qua PowerShell.
- Tu dong uu tien Vietnam, vi-VN hoac Microsoft An; them chon giong, chinh toc do 140-220 va nut nghe thu offline.
- Luu `voice_name` va `voice_rate` vao `config.json`, tu dong bo sung gia tri mac dinh khi doc config cu.
- Giu mot worker `queue.Queue` xu ly tuan tu; OneCore duoc tong hop thanh WAV tam va phat tren worker, khong lam dung giao dien.
- Cap nhat `PROJECT_SPEC.md` len v1.5; khong them ket noi mang, doc RAM hoac gui phim vao game.
