import ctypes
import threading
import time
import tkinter as tk
from tkinter import ttk
import winsound
import keyboard
import pyttsx3

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
GAME_SPEED = 1.7

# 1. CƠ SỞ DỮ LIỆU CÔNG NGHỆ & LỢI THẾ CHUYÊN BIỆT VĂN MINH
CIV_PROFILES = {
    "Tây Ban Nha (Spanish)": {
        "passive": "Lò rèn 0 Vàng | Thợ xây nhanh +30% | Dân nhận +20 Vàng mỗi công nghệ.",
        "special_alerts": [
            (600, "Dân 30: Cắt ngay 5 dân đào 650 Đá để dựng Lâu đài đầu Đời 3!", "Cắt năm dân đào sáu trăm năm mươi đá."),
            (720, "Chạm Đời 2: Bấm toàn bộ nâng cấp Lò rèn (tốn 0 Vàng)!", "Nâng cấp lò rèn không tốn vàng ngay."),
            (1020, "Đời 3: Dựng Lâu đài đẻ Conquistador đi càn bãi vàng địch!", "Dựng lâu đài đẻ Conquistador."),
            (1800, "Đời 4: Nâng Supremacy ở Lâu đài biến 50 dân thành siêu chiến binh!", "Nâng Supremacy ở lâu đài."),
        ],
    },
    "Franks (Pháp)": {
        "passive": "Nâng cấp Ruộng MIỄN PHÍ | Ngựa +20% máu | Lâu đài rẻ hơn.",
        "special_alerts": [
            (610, "Đời 2: BỎ QUA nâng cấp ruộng ở Mill (đã miễn phí) -> Dồn thực đẻ dân!", "Bỏ qua nâng cấp ruộng, dồn thực đẻ dân."),
            (930, "Đời 3: Dựng ngay 2-3 Chuồng ngựa (Ctrl+D) xả Knight (máu trâu sẵn)!", "Xây hai đến ba chuồng ngựa xả Knight."),
            (1350, "Giữa Đời 3: Dựng Lâu đài nâng Chivalry (ngựa đẻ nhanh +40%)!", "Dựng lâu đài nâng Chivalry."),
        ],
    },
    "Burgundians": {
        "passive": "Công nghệ Kinh tế mở SỚM HƠN 1 ĐỜI | Cavalier nâng ngay từ Đời 3!",
        "special_alerts": [
            (180, "ĐẶC QUYỀN ĐỜI 1: Đủ 100 Thực 50 Gỗ -> Nâng Rìu gỗ (Double-Bit Axe) NGAY ĐỜI 1!", "Đặc quyền Burgundians: Nâng rìu gỗ ngay từ đời một!"),
            (620, "ĐẶC QUYỀN ĐỜI 2: Nâng Cưa gỗ (Bow Saw) & Xe cút kít NGAY ĐỜI 2!", "Nâng cưa gỗ đời ba ngay trong đời hai!"),
            (960, "ĐẶC QUYỀN ĐỜI 3: Nâng thẳng Cavalier (Kỵ binh nặng) ngay ở Đời 3!", "Nâng cấp Cavalier ngay tại đời ba!"),
        ],
    },
    "Romans (La Mã)": {
        "passive": "Dân làm việc nhanh +5% | Bọ cạp (Scorpion) rẻ -60% vàng & hưởng Ballistics.",
        "special_alerts": [
            (620, "Đời 2: Nếu bị ép -> Đẻ bộ binh (giáp x2) càn thẳng vào cung địch!", "Đẻ bộ binh giáp đôi phản công."),
            (980, "Đời 3: Xây Xưởng công thành (Ctrl+F) xả Bọ cạp + Đại học nâng Ballistics!", "Xả bọ cạp và nâng bắn đón Ballistics."),
            (1750, "Đời 4: Nâng Legionary + Centurion (tăng tốc đánh cho bộ binh)!", "Nâng cấp Legionary và Centurion."),
        ],
    },
    "Britons (Anh)": {
        "passive": "Nhà chính rẻ -50% Gỗ ở Đời 3 | Cung thủ bắn xa +1/+2 tầm.",
        "special_alerts": [
            (610, "Đời 2: Giữ 8-10 dân đào Vàng + Nâng Fletching ở Lò rèn.", "Giữ tám đến mười dân đào vàng."),
            (920, "Đời 3: TC chỉ tốn 137 Gỗ -> Dựng ngay 3-4 TC + Nâng Crossbow & Bodkin Arrow!", "Nhà chính siêu rẻ, dựng ngay bốn nhà chính và nâng nỏ."),
            (1750, "Đời 4: Nâng Arbalester + Yeomen (Lâu đài) để bắn vượt tầm mọi trụ!", "Nâng Arbalester và Yeomen."),
        ],
    },
    "Khmer": {
        "passive": "Không cần xây nhà điều kiện để lên đời | Nông dân làm ruộng không cần nộp Thực ở TC/Mill.",
        "special_alerts": [
            (0, "Đời 1: Không cần nhà điều kiện để lên đời; nông dân làm ruộng không cần về TC/Mill nộp Thực.", "Khmer không cần nhà điều kiện; dân làm ruộng không cần nộp Thực."),
            (850, "Lên Đời 3 sớm: Tận dụng nhịp lên đời linh hoạt, chuẩn bị chuyển sang quân chủ lực.", "Khmer nên chủ động lên Đời ba sớm."),
            (1050, "Đời 3: Dựng Lâu đài xả Voi Ballista; dùng quân cơ động hỗ trợ.", "Đời ba, dùng Voi Ballista làm quân chủ lực."),
            (1600, "Đời 4: Bổ sung Hussar để quấy phá và hỗ trợ đội hình Voi Ballista.", "Đời bốn, bổ sung Hussar cho đội hình."),
        ],
    },
    "Mongols (Mông Cổ)": {
        "passive": "Thợ săn làm thịt nhanh hơn +40%.",
        "special_alerts": [
            (0, "Đời 1: Câu Heo và lùa Hươu cực sớm để tận dụng tốc độ săn +40%.", "Mông Cổ: câu Heo và lùa Hươu thật sớm."),
            (480, "Đời 1: Nhắm lên Đời 2 ở 18-19 dân; ưu tiên thịt từ Heo và Hươu.", "Nhắm lên đời hai ở mười tám đến mười chín dân."),
            (900, "Đời 3: Dựng Lâu đài xả Mangudai, kết hợp Xe húc tốc độ cao.", "Đời ba, kết hợp Mangudai với Xe húc tốc độ cao."),
            (1550, "Đời 4: Nâng cấp đội Mangudai và dùng Xe húc siêu tốc phá công trình.", "Đời bốn, dùng Mangudai và Xe húc siêu tốc."),
        ],
    },
    "Bohemians": {
        "passive": "Nâng cấp Lò rèn dùng Thực thay Vàng | Công nghệ Tu viện rẻ hơn 50%.",
        "special_alerts": [
            (930, "Đời 3: Xây Xưởng công thành, xả Xe pháo (Hussite Wagon) làm tuyến quân chủ lực.", "Đời ba, xây Xe pháo Hussite Wagon."),
            (1500, "Đời 4: Nâng Houfnice và Halberdier; phối hợp cùng Hussite Wagon.", "Đời bốn, kết hợp Houfnice, Halberdier và Hussite Wagon."),
        ],
    },
}

# 2. LÝ THUYẾT KINH TẾ & TIMELINE CHUẨN (4V4)
STRATEGIES = {
    "POCKET (Trong cánh - Fast Castle)": [
        (0, "Dân 1-3: Bấm Q->Q xây 2 Nhà E -> 6 dân ăn cừu.", "Bắt đầu: Xây hai nhà E, sáu dân làm cừu."),
        (140, "Dân 7-10: Bấm Q->E xây Nhà gỗ -> 4 dân chặt gỗ.", "Dân bảy xây nhà gỗ."),
        (230, "Dân 11-15: D11 câu Heo 1 | D12 Q->W xây Mill quả | D13 Q->Q Nhà E.", "Câu heo một và xây nhà quả."),
        (350, "Dân 16-24: Câu Heo 2 | D18 Nhà E | Cắt 3 dân Q->R đào Vàng.", "Câu heo hai, cắt ba dân đào vàng."),
        (530, "Lên Đời 2 (~9:00): Nâng Loom -> Bấm Đời 2 ở 24-25 dân (Bỏ qua Nhà lính).", "Nâng dệt vải và bấm lên đời hai."),
        (660, "Chạm Đời 2 (~11:10): Xây ngay CHỢ + LÒ RÈN (đủ 2 nhà lên Đời 3).", "Xây ngay chợ và lò rèn để nhảy đời ba."),
        (740, "Lên Đời 3 (~12:30): Đủ 800T 200V -> Bấm lên Đời 3 ngay lập tức!", "Đủ tài nguyên, bấm lên đời ba ngay."),
        (920, "Chạm Đời 3 (~15:30): Dựng +2 TC (Tab -> Shift+Q) | Nâng Cưa gỗ + Giáp ngựa.", "Xây thêm hai nhà chính, bơm dân liên tục."),
        (1150, "Nhịp 2 (Phút 19-22): Xuất 6-8 quân chủ lực bọc hậu cứu cánh!", "Xuất sáu đến tám quân chủ lực cứu cánh."),
        (1500, "Giữa Đời 3 (~70 dân): Nâng Xe kéo (Hand Cart) | Chuẩn bị 1000T 800V.", "Nâng xe kéo ở nhà chính."),
        (1700, "Nhịp 3 & Lên Đời 4 (Phút 28-32): Bấm Đời 4 | Chốt 120 dân (45R:45V:25G).", "Bấm lên đời bốn và chốt một trăm hai mươi dân."),
        (2100, "PHÚT 35 (BẮT BUỘC 4v4): Xây 3-4 Chợ góc map -> Xả 35-40 Xe thồ!", "Phút ba lăm rồi, xây chợ chạy bốn mươi xe thồ ngay!"),
    ],
    "FLANK (Ngoài cánh - Thủ & Phản công)": [
        (0, "Dân 1-3: Bấm Q->Q xây 2 Nhà E -> 6 dân cừu | Ngựa dò tìm hướng địch.", "Ngoài cánh: Xây hai nhà E, cho ngựa dò tìm địch."),
        (140, "Dân 7-10: Bấm Q->E xây Nhà gỗ -> 4 dân chặt gỗ.", "Dân bảy xây nhà gỗ."),
        (230, "Dân 11-15: Câu Heo 1 | D12 Q->W Mill quả | D13 Q->Q Nhà E.", "Câu heo một và xây nhà quả."),
        (350, "Dân 16-20: Câu Heo 2 | Rào nhỏ (Small Wall) bịt khe hở quanh nhà.", "Bắt đầu rào nhỏ bịt khe hở quanh nhà."),
        (470, "Lên Đời 2 (~8:00): Nâng Loom -> Bấm Đời 2 ở 20-21 dân | 60% xây Nhà lính.", "Bấm lên đời hai và xây nhà lính."),
        (600, "Chạm Đời 2 (~10:10): Nâng Rìu gỗ | Đẻ 3-4 Giáo (để Stand Ground) hoặc Lao.", "Nâng rìu gỗ, đẻ lính khắc chế phòng thủ."),
        (720, "Giữa Đời 2: Cứ 60 gỗ bấm Q->A đóng 1 Ruộng (đủ 16) | 6-8 dân Vàng.", "Đóng đều mười sáu ruộng và đào vàng."),
        (950, "Lên Đời 3 (~16:00): Xây thêm đúng 1 LÒ RÈN (không xây Chợ) -> Nâng Xe cút kít -> Đời 3.", "Xây lò rèn, nâng xe cút kít và bấm lên đời ba."),
        (1140, "Chạm Đời 3 (~19:00): Dựng 1 Lâu đài khóa cửa nhà + xây +2 TC.", "Dựng lâu đài khóa cửa nhà và xây thêm hai nhà chính."),
        (1800, "Phút 30+: Ép 120 dân | Phút 35 chạy 35-40 Xe thồ + Pháo đẩy tuyến đầu.", "Chuẩn bị chạy xe thồ và pháo đẩy nhà."),
    ],
}

# 3. KỊCH BẢN PHÒNG THỦ & TÀN CUỘC (BẤM F8 ĐỂ LẬT NHANH)
DEFENSE_SCENARIOS = [
    "Kịch bản (F8): Bình thường — Bấm Tab->Shift+Q giữ nhịp dân.",
    "ĐỊCH ĐÁNH CỰC SỚM (Phút 8-11): Bịt móng Nhà E (Quick Wall) + Nâng Loom lấy 6 dân đập lại!",
    "ĐỊCH ĐÁNH ĐỜI 2 (Phút 11-15): Đẻ Giáo trị Ngựa / Ném lao trị Cung + Cắm Chòi canh mỏ vàng + Alt+F gọi cánh!",
    "ĐỊCH FAST CASTLE (Phút 17-22): Nâng Tường đá + Đẻ 6-8 Giáo (Pikeman) + Xây Chùa đẻ 2 Thầy tu thu phục Knight!",
    "GẶP BÃI GÀ / HẾT THỊT: Gà xa TC -> xây Mill ăn xong đóng 4 ruộng quanh Mill.",
    "TÀN CUỘC HẾT VÀNG: Chạy 40 Xe thồ + Bán Thực/Gỗ + Spam bộ ba Trash (Halberdier + Skirmisher + Hussar).",
]


class VoiceEngine:
    def __init__(self):
        self.enabled = True

    def speak(self, text):
        if not self.enabled:
            return
        threading.Thread(target=self._run_speech, args=(text,), daemon=True).start()

    def _run_speech(self, text):
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 185)
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass


class TacticalOverlay:
    def __init__(self, master, strategy_name, civ_name, voice_engine):
        self.win = tk.Toplevel(master)
        self.win.title("AoE2 HUD v1.1")
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.88)
        self.win.configure(bg="#121417")
        self.win.geometry("+15+85")

        self.strategy_name = strategy_name
        self.civ_name = civ_name
        self.voice = voice_engine

        self.running = False
        self.elapsed_real = 0.0
        self.last_tick = None
        self.tip_idx = 0
        self.last_step_idx = -1
        self.last_civ_idx = -1
        self.compact_mode = False
        self.locked = True
        self._drag_x = 0
        self._drag_y = 0

        # Bộ theo dõi chuỗi thao tác tay thực tế (Input State Machine)
        self.action_timestamps = []
        self.last_key = ""
        self.last_key_time = 0.0
        self.held_modifiers = set()
        self.houses_built = 0
        self.farms_built = 0
        self.has_lumber = False
        self.has_mill = False
        self.first_military_time = None
        self.has_blacksmith = False
        self.last_tc_press = time.time()
        self.last_tc_warn = 0.0
        self.live_feedback = "Chờ bấm F9 để bắt đầu theo dõi thao tác tay..."

        self._build_ui()
        self._bind_drag()
        self.win.update_idletasks()
        self.set_click_through(True)
        self._register_hooks()
        self._update_loop()

    def set_click_through(self, enable):
        hwnd = ctypes.windll.user32.GetParent(self.win.winfo_id()) or self.win.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enable:
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT)
        else:
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (style | WS_EX_LAYERED) & ~WS_EX_TRANSPARENT)

    def _bind_drag(self):
        self.win.bind("<ButtonPress-1>", lambda e: setattr(self, "_drag_x", e.x) or setattr(self, "_drag_y", e.y))
        self.win.bind("<B1-Motion>", self._on_move)

    def _on_move(self, event):
        if not self.locked:
            x = self.win.winfo_x() + (event.x - self._drag_x)
            y = self.win.winfo_y() + (event.y - self._drag_y)
            self.win.geometry(f"+{x}+{y}")

    def _build_ui(self):
        self.header = tk.Frame(self.win, bg="#1e2229", pady=2, padx=6)
        self.header.pack(fill="x")

        self.lbl_time = tk.Label(self.header, text="00:00 [F9]", font=("Consolas", 9, "bold"), fg="#ff5252", bg="#1e2229")
        self.lbl_time.pack(side="left")

        self.lbl_eapm = tk.Label(self.header, text=" | EAPM:0", font=("Consolas", 8, "bold"), fg="#4fc3f7", bg="#1e2229")
        self.lbl_eapm.pack(side="left")

        self.lbl_lock = tk.Label(self.header, text="🔒", font=("Segoe UI", 8), fg="#90a4ae", bg="#1e2229", padx=4)
        self.lbl_lock.pack(side="left")

        short_civ = self.civ_name.split(" (")[0]
        self.lbl_mode = tk.Label(self.header, text=short_civ, font=("Segoe UI", 8, "bold"), fg="#ffd54f", bg="#1e2229")
        self.lbl_mode.pack(side="right")

        # Dòng phản hồi theo thao tác tay thực tế
        self.lbl_hand = tk.Label(self.win, text=self.live_feedback, font=("Consolas", 8, "bold"), fg="#00e5ff", bg="#161b22", anchor="w", padx=6, pady=2)
        self.lbl_hand.pack(fill="x")

        # Dòng cảnh báo khẩn cấp
        self.lbl_alert = tk.Label(
            self.win, text="", font=("Segoe UI", 8, "bold"), fg="#ff5252",
            bg="#121417", anchor="w", wraplength=340, justify="left"
        )

        # Bước chiến thuật chính
        self.lbl_current = tk.Label(self.win, text="", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#121417", wraplength=340, justify="left", anchor="w")
        self.lbl_current.pack(fill="x", padx=6, pady=(4, 2))

        self.detail_frame = tk.Frame(self.win, bg="#121417")
        self.detail_frame.pack(fill="x")

        # Gợi ý công nghệ chuyên biệt của Văn minh
        self.lbl_civ = tk.Label(
            self.detail_frame, text=f"★ {CIV_PROFILES[self.civ_name]['passive']}",
            font=("Segoe UI", 8, "bold"), fg="#81c784", bg="#161b22", wraplength=340, justify="left", anchor="w", padx=6, pady=2
        )
        self.lbl_civ.pack(fill="x")

        # Kịch bản đối phó
        self.lbl_tip = tk.Label(self.detail_frame, text=DEFENSE_SCENARIOS[0], font=("Segoe UI", 8, "italic"), fg="#ff8a65", bg="#1a1d24", wraplength=340, justify="left", anchor="w", padx=6, pady=2)
        self.lbl_tip.pack(fill="x")

        lbl_keys = tk.Label(
            self.detail_frame,
            text="F6:Gọn | F7:Kéo | F8:Thủ | F9:Chạy | Alt+F:Kịch bản | Ctrl+F9:Reset",
            font=("Consolas", 7), fg="#607d8b", bg="#121417", wraplength=340
        )
        lbl_keys.pack(pady=1)

    def _on_key_event(self, event):
        name = (event.name or "").lower()
        for side in ("left ", "right "):
            if name.startswith(side):
                name = name[len(side):]
                break

        if name in ("ctrl", "alt", "shift"):
            if event.event_type == "down":
                self.held_modifiers.add(name)
            else:
                self.held_modifiers.discard(name)
            return
        if event.event_type != "down":
            return

        now = time.time()

        if name not in ("f6", "f7", "f8", "f9", "shift", "ctrl", "alt"):
            self.action_timestamps.append(now)

        if name in ("tab", "h"):
            self.last_tc_press = now

        if not self.running:
            self.last_key = name
            self.last_key_time = now
            return

        if "alt" in self.held_modifiers and name == "f":
            self.tip_idx = self._defense_scenario_for_time(self.elapsed_real * GAME_SPEED)
            self.live_feedback = "Alt+F: Đã chọn kịch bản phòng thủ theo thời gian | Giữ nhịp dân: Tab -> Shift+Q"
            self.voice.speak("Giữ nhịp đẻ dân. Bấm Tab rồi Shift Q.")
            self.last_key = ""
            self.last_key_time = now
            return

        if "ctrl" in self.held_modifiers and name in ("a", "s", "d", "f", "b"):
            buildings = {
                "a": "barracks",
                "s": "archery_range",
                "d": "stable",
                "f": "siege_workshop",
                "b": "blacksmith",
            }
            building = buildings[name]
            if building == "blacksmith":
                self.has_blacksmith = True
            self._report_military_action(building, "Đã chọn")
            self.last_key = ""
            self.last_key_time = now
            return

        # Nhận diện chuỗi phím xây nhà dân sự và quân sự trong vòng 1.5 giây.
        if (now - self.last_key_time) <= 1.5:
            if self.last_key == "q":
                if name == "q":
                    self.houses_built += 1
                    self.live_feedback = f"Tay bấm Q->Q: Đã đặt ~{self.houses_built} Nhà E | Tiếp: Đẻ dân & gom thực"
                elif name == "e":
                    self.has_lumber = True
                    self.live_feedback = "Tay bấm Q->E: Đã đặt Nhà gỗ | Tiếp: Đủ 4 dân gỗ -> Dân 11 câu Heo"
                elif name == "w":
                    self.has_mill = True
                    self.live_feedback = "Tay bấm Q->W: Đã đặt Nhà quả (Mill) | Tiếp: Đủ 4 dân quả"
                elif name == "a":
                    self.farms_built += 1
                    self.live_feedback = f"Tay bấm Q->A: Đã đặt ~{self.farms_built}/16 Ruộng | Tiếp: Cứ 60 gỗ đóng tiếp"
                elif name == "r":
                    self.live_feedback = "Tay bấm Q->R: Đã đặt Mỏ Vàng/Đá | Tiếp: Giữ đều dân khai thác"
            elif self.last_key == "w":
                military_buildings = {
                    "q": "barracks",
                    "w": "archery_range",
                    "e": "stable",
                    "r": "siege_workshop",
                }
                building = military_buildings.get(name)
                if building:
                    if self.first_military_time is None:
                        self.first_military_time = self.elapsed_real
                    self._report_military_action(building, "Đã đặt")

        self.last_key = name
        self.last_key_time = now

    @staticmethod
    def _defense_scenario_for_time(game_sec):
        if game_sec >= 1800:
            return 5
        if game_sec >= 1020:
            return 3
        if game_sec >= 660:
            return 2
        if game_sec >= 480:
            return 1
        return 0

    def _report_military_action(self, building, action):
        if building == "stable":
            if self.civ_name.startswith("Franks"):
                guidance = "Ngựa: ưu tiên Giáp Lò rèn; Franks bỏ qua Bloodlines."
            else:
                guidance = "Ngựa: ưu tiên Giáp Lò rèn, rồi Bloodlines."
        elif building == "archery_range":
            if self.civ_name.startswith("Britons"):
                guidance = "Cung: Fletching/Bodkin Arrow trước, sau đó Yeomen; bỏ qua Thumb Ring."
            else:
                guidance = "Cung: ưu tiên Fletching, rồi Bodkin Arrow."
        elif building == "siege_workshop":
            if self.civ_name in ("Romans (La Mã)", "Khmer"):
                guidance = "Xưởng công thành: dùng Bọ cạp và nghiên cứu Ballistics."
            else:
                guidance = "Xưởng công thành: ưu tiên Ballistics ở Đại học."
        elif building == "blacksmith":
            if self.civ_name.startswith("Tây Ban Nha"):
                guidance = "Lò rèn: nâng cấp không tốn Vàng."
            else:
                guidance = "Lò rèn: ưu tiên nâng Giáp trước Công cho quân chủ lực."
        else:
            guidance = "Nhà lính: ưu tiên nâng Giáp bộ binh tại Lò rèn."

        building_names = {
            "barracks": "Nhà lính",
            "archery_range": "Nhà cung",
            "stable": "Chuồng ngựa",
            "siege_workshop": "Xưởng công thành",
            "blacksmith": "Lò rèn",
        }
        self.live_feedback = f"{action} {building_names[building]} | {guidance}"
        self.voice.speak(guidance)

    def _should_warn_blacksmith(self):
        return (
            self.running
            and self.first_military_time is not None
            and not self.has_blacksmith
            and self.elapsed_real - self.first_military_time >= 90
        )

    def _register_hooks(self):
        keyboard.unhook_all()
        keyboard.hook(self._on_key_event)
        keyboard.add_hotkey("f6", self.toggle_compact)
        keyboard.add_hotkey("f7", self.toggle_lock)
        keyboard.add_hotkey("f8", self.cycle_tip)
        keyboard.add_hotkey("f9", self.toggle_timer)
        keyboard.add_hotkey("ctrl+f9", self.reset_timer)

    def toggle_compact(self):
        self.compact_mode = not self.compact_mode
        if self.compact_mode:
            self.detail_frame.pack_forget()
        else:
            self.detail_frame.pack(fill="x")

    def toggle_lock(self):
        self.locked = not self.locked
        self.set_click_through(self.locked)
        self.lbl_lock.config(text="🔒" if self.locked else "✋ KÉO", fg="#90a4ae" if self.locked else "#00e5ff")

    def toggle_timer(self):
        self.running = not self.running
        if self.running:
            now = time.time()
            self.last_tick = now
            self.last_tc_press = now
            self.live_feedback = "Đang theo dõi phím: Bấm Q->Q xây ngay 2 Nhà E đầu trận!"
            winsound.Beep(880, 100)
        else:
            winsound.Beep(440, 100)

    def cycle_tip(self):
        self.tip_idx = (self.tip_idx + 1) % len(DEFENSE_SCENARIOS)

    def reset_timer(self):
        self.running = False
        self.elapsed_real = 0.0
        self.last_step_idx = -1
        self.last_civ_idx = -1
        self.last_key = ""
        self.last_key_time = 0.0
        self.houses_built = 0
        self.farms_built = 0
        self.first_military_time = None
        self.has_blacksmith = False
        self.held_modifiers.clear()
        self.action_timestamps.clear()
        self.live_feedback = "Đã Reset — Bấm F9 khi vào trận mới."
        winsound.Beep(330, 120)

    def _update_loop(self):
        if not self.win.winfo_exists():
            return
        now = time.time()
        if self.running and self.last_tick is not None:
            self.elapsed_real += now - self.last_tick
            self.last_tick = now

        self.action_timestamps = [t for t in self.action_timestamps if now - t <= 60.0]
        self.lbl_eapm.config(text=f" | EAPM:{len(self.action_timestamps)}")
        self.lbl_hand.config(text=f"🖐 {self.live_feedback}")

        game_sec = int(self.elapsed_real * GAME_SPEED)
        mins, secs = divmod(game_sec, 60)
        status = "RUN" if self.running else "PAUSE(F9)"
        self.lbl_time.config(text=f"{mins:02d}:{secs:02d} [{status}]", fg="#00e676" if self.running else "#ff5252")

        # Cảnh báo quên bấm TC hoặc nâng cấp Lò rèn.
        tc_idle_sec = now - self.last_tc_press
        alerts = []
        if self._should_warn_blacksmith():
            alerts.append("⚠ Đã có nhà quân 90s: Bấm Ctrl+B nâng Giáp/Công!")
        if self.running and game_sec < 1800 and tc_idle_sec > 28:
            alerts.append(f"⚠ {int(tc_idle_sec)}s chưa bấm TC! Bấm Tab -> Shift+Q ngay")

        if alerts:
            self.lbl_alert.config(text=" | ".join(alerts))
            if not self.lbl_alert.winfo_ismapped():
                self.lbl_alert.pack(fill="x", padx=6, before=self.lbl_current)
            if self.running and game_sec < 1800 and tc_idle_sec > 28 and now - self.last_tc_warn > 25:
                self.last_tc_warn = now
                self.voice.speak("Quên đẻ dân rồi!")
        else:
            if self.lbl_alert.winfo_ismapped():
                self.lbl_alert.pack_forget()

        # Cập nhật bước chiến thuật chung
        steps = STRATEGIES[self.strategy_name]
        curr_idx = 0
        for i, (t, _, _) in enumerate(steps):
            if game_sec >= t:
                curr_idx = i
            else:
                break

        if self.running and curr_idx != self.last_step_idx:
            self.last_step_idx = curr_idx
            winsound.Beep(1000, 80)
            self.voice.speak(steps[curr_idx][2])

        self.lbl_current.config(text=f"▶ {steps[curr_idx][1]}")

        # Cập nhật gợi ý công nghệ chuyên biệt của Văn minh theo mốc thời gian
        civ_alerts = CIV_PROFILES[self.civ_name]["special_alerts"]
        civ_idx = -1
        for i, (t, _, _) in enumerate(civ_alerts):
            if game_sec >= t:
                civ_idx = i
            else:
                break

        if civ_idx >= 0:
            if self.running and civ_idx != self.last_civ_idx:
                self.last_civ_idx = civ_idx
                self.voice.speak(civ_alerts[civ_idx][2])
            self.lbl_civ.config(text=f"★ CÔNG NGHỆ VĂN MINH: {civ_alerts[civ_idx][1]}")
        else:
            self.lbl_civ.config(text=f"★ {CIV_PROFILES[self.civ_name]['passive']}")

        if not self.compact_mode:
            self.lbl_tip.config(text=DEFENSE_SCENARIOS[self.tip_idx])

        self.win.after(250, self._update_loop)


class LauncherApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AoE2:DE Tactical Companion v1.1")
        self.root.geometry("430x310")
        self.root.configure(bg="#181b20")
        self.root.resizable(False, False)

        self.voice = VoiceEngine()
        self.hud = None
        self._build_launcher()

    def _build_launcher(self):
        tk.Label(self.root, text="AOE2:DE TACTICAL COMPANION v1.1", font=("Segoe UI", 12, "bold"), fg="#ffd54f", bg="#181b20").pack(pady=(15, 4))
        tk.Label(self.root, text="Lý thuyết chuẩn • Theo dõi phím thực tế • Công nghệ Văn minh", font=("Segoe UI", 8), fg="#90a4ae", bg="#181b20").pack(pady=(0, 14))

        frame = tk.Frame(self.root, bg="#181b20", padx=25)
        frame.pack(fill="x")

        tk.Label(frame, text="1. Chọn Vị trí thi đấu:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_pos = ttk.Combobox(frame, values=list(STRATEGIES.keys()), state="readonly")
        self.cb_pos.current(0)
        self.cb_pos.pack(fill="x", pady=(3, 10))

        tk.Label(frame, text="2. Chọn Văn minh của bạn:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_civ = ttk.Combobox(frame, values=list(CIV_PROFILES.keys()), state="readonly")
        self.cb_civ.current(0)
        self.cb_civ.pack(fill="x", pady=(3, 10))

        self.var_voice = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame, text="Bật Trợ lý Giọng nói nhắc việc & công nghệ văn minh", variable=self.var_voice,
            font=("Segoe UI", 9), fg="#81c784", bg="#181b20", selectcolor="#263238",
            activebackground="#181b20", activeforeground="#81c784",
            command=lambda: setattr(self.voice, "enabled", self.var_voice.get())
        ).pack(anchor="w", pady=(0, 14))

        btn_launch = tk.Button(
            self.root, text="▶ KHỞI CHẠY HUD OVERLAY", font=("Segoe UI", 10, "bold"),
            fg="#121417", bg="#00e676", activebackground="#00c853", relief="flat", pady=8, cursor="hand2",
            command=self.launch_hud
        )
        btn_launch.pack(fill="x", padx=25)

    def launch_hud(self):
        if self.hud and self.hud.win.winfo_exists():
            self.hud.win.destroy()
        self.hud = TacticalOverlay(self.root, self.cb_pos.get(), self.cb_civ.get(), self.voice)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    LauncherApp().run()