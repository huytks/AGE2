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

CIV_BONUSES = {
    "Romans (Tỷ lệ thắng cao nhất)": "Ưu tiên Legionary + Heavy Scorpion ở khe hẹp. Dân làm nhanh +5%.",
    "Tây Ban Nha (Spanish)": "Dân 30 cắt 5 dân đào 650 Đá -> Đời 3 dựng Lâu đài đẻ Conquistador.",
    "Franks (Pháp)": "Bỏ qua nâng cấp ruộng ở Mill. Đời 3 xả Knight từ 2-3 Nhà ngựa.",
    "Britons (Anh)": "Giữ 8-10 dân vàng. Đời 3 nâng Crossbowman + Bodkin Arrow ngay.",
    "Bohemians": "Map kín: Lên Đời 3-4 đánh Xe pháo + Pháo + Lính giáo.",
    "Khác (Chuẩn chung)": "Đẻ dân 3 TC lên 120 dân trước phút 32, phút 35 chạy 40 Xe thồ.",
}

STRATEGIES = {
    "POCKET (Trong cánh - Fast Castle)": [
        (0, "Dân 1-3: 2 Nhà E -> 6 dân làm cừu.", "Bắt đầu trận đấu. Sáu dân làm cừu."),
        (150, "Dân 7-10 (~2:30): Xây Nhà gỗ -> 4 dân gỗ.", "Dân bảy xây nhà gỗ."),
        (240, "Dân 11-15 (~4:00): D11 câu Heo 1 | D12 Mill quả | D13 Nhà E.", "Câu heo một và xây nhà quả."),
        (360, "Dân 16-24 (~6:00): Heo 2 | D18 Nhà E | 3 dân đào Vàng.", "Câu heo hai, cắt ba dân đào vàng."),
        (540, "Lên Đời 2 (~9:00): Nâng Loom -> Bấm Đời 2 ở 24-25 dân.", "Nâng dệt vải và bấm lên đời hai."),
        (670, "Đời 2 (~11:10): Xây Chợ + Lò rèn -> Nâng Rìu gỗ.", "Xây chợ và lò rèn để nhảy đời ba."),
        (750, "Lên Đời 3 (~12:30): Đủ 800T 200V -> Bấm Đời 3 ngay!", "Bấm lên đời ba ngay lập tức."),
        (930, "Đời 3 (~15:30): Dựng ngay +2 Nhà chính (TC) | Nâng Cưa gỗ.", "Xây thêm hai nhà chính, bơm dân liên tục."),
        (1200, "Phút 20: Xuất 6-8 quân chủ lực cứu cánh | 70 dân nâng Xe kéo.", "Xuất quân hỗ trợ đồng đội ngoài cánh."),
        (1680, "Phút 28: Bấm Đời 4 (1000T 800V) | Chốt 120 dân.", "Chuẩn bị lên đời bốn, chốt một trăm hai mươi dân."),
        (2100, "PHÚT 35: Xây 3-4 Chợ góc map -> Xả 35-40 Xe thồ!", "Phút ba lăm rồi, xây chợ chạy bốn mươi xe thồ ngay."),
    ],
    "FLANK (Ngoài cánh - Thủ & Phản công)": [
        (0, "Dân 1-3: 2 Nhà E -> 6 dân cừu | Ngựa dò tìm hướng địch.", "Ngoài cánh, cho ngựa dò tìm nhà địch."),
        (150, "Dân 7-10 (~2:30): Xây Nhà gỗ -> 4 dân gỗ.", "Dân bảy xây nhà gỗ."),
        (240, "Dân 11-15 (~4:00): Câu Heo 1 | D12 Mill quả | D13 Nhà E.", "Câu heo một và xây nhà quả."),
        (360, "Dân 16-20 (~6:00): Heo 2 | Rào nhỏ (Small Wall) quanh nhà.", "Bắt đầu rào nhỏ bịt khe hở quanh nhà."),
        (480, "Lên Đời 2 (~8:00): Loom -> Đời 2 ở 20-21 dân | 60% xây Nhà lính.", "Bấm lên đời hai và xây nhà lính."),
        (610, "Đời 2 (~10:10): Rìu gỗ + Ruộng | Đẻ 3-4 Giáo hoặc Skirmisher thủ.", "Nâng rìu gỗ, đẻ lính khắc chế phòng thủ."),
        (720, "Giữa Đời 2 (~12:00): Cứ 60 gỗ đóng 1 Ruộng (đủ 16) | 6-8 Vàng.", "Đóng đều ruộng và đào vàng lên đời."),
        (960, "Lên Đời 3 (~16:00): Lò rèn -> Xe cút kít -> Đời 3 | Đào 650 Đá.", "Xây lò rèn, lên đời ba và đào đá xây lâu đài."),
        (1140, "Đời 3 (~19:00): Dựng 1 Lâu đài khóa cửa nhà + xây +2 TC.", "Dựng lâu đài khóa cửa nhà và xây thêm hai nhà chính."),
        (1800, "Phút 30+: Ép 120 dân | Phút 35 chạy 35-40 Xe thồ + Pháo đẩy.", "Chuẩn bị chạy xe thồ và pháo đẩy nhà."),
    ],
}

COUNTERS = [
    "Khắc chế (F11): Bình thường",
    "Gặp BÃI GÀ: Không lùa được! Xa TC -> xây Mill ăn xong đóng 4 ruộng.",
    "Địch đánh NGỰA: Đẻ Giáo (Halberdier) + nâng Giáp bộ binh.",
    "Địch đánh CUNG: Đẻ Ném lao (Skirmisher) + nâng Giáp cung ở Lò rèn.",
    "Địch đánh PHÁO / BỌ CẠP: Đẻ Pháo (Bombard Cannon) hoặc Ngựa (Hussar).",
    "HẾT VÀNG CUỐI GAME: Bán Thực/Gỗ ở Chợ + Spam Giáo + Ném lao + Hussar.",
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
            engine.setProperty("rate", 180)
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass


class TacticalOverlay:
    def __init__(self, master, strategy_name, civ_name, voice_engine):
        self.win = tk.Toplevel(master)
        self.win.title("AoE2 HUD")
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.87)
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
        self.compact_mode = False
        self.locked = True
        self._drag_x = 0
        self._drag_y = 0

        # Biến theo dõi thao tác thời gian thực
        self.action_timestamps = []
        self.last_tc_press = time.time()
        self.last_tc_warn = 0.0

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

        self.lbl_eapm = tk.Label(self.header, text=" | EAPM: 0", font=("Consolas", 8, "bold"), fg="#4fc3f7", bg="#1e2229")
        self.lbl_eapm.pack(side="left")

        self.lbl_lock = tk.Label(self.header, text="🔒", font=("Segoe UI", 8), fg="#90a4ae", bg="#1e2229", padx=4)
        self.lbl_lock.pack(side="left")

        short_mode = "POCKET" if "POCKET" in self.strategy_name else "FLANK"
        self.lbl_mode = tk.Label(self.header, text=short_mode, font=("Segoe UI", 8, "bold"), fg="#ffd54f", bg="#1e2229")
        self.lbl_mode.pack(side="right")

        # Thanh cảnh báo thao tác thời gian thực
        self.lbl_alert = tk.Label(self.win, text="", font=("Segoe UI", 8, "bold"), fg="#ff5252", bg="#121417", anchor="w")

        self.lbl_current = tk.Label(self.win, text="", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#121417", wraplength=325, justify="left", anchor="w")
        self.lbl_current.pack(fill="x", padx=6, pady=(4, 2))

        self.detail_frame = tk.Frame(self.win, bg="#121417")
        self.detail_frame.pack(fill="x")

        self.lbl_next = tk.Label(self.detail_frame, text="", font=("Segoe UI", 8), fg="#90a4ae", bg="#121417", wraplength=325, justify="left", anchor="w")
        self.lbl_next.pack(fill="x", padx=6, pady=(0, 2))

        self.lbl_civ = tk.Label(self.detail_frame, text=f"★ {CIV_BONUSES[self.civ_name]}", font=("Segoe UI", 8), fg="#81c784", bg="#161b22", wraplength=325, justify="left", anchor="w", padx=6, pady=2)
        self.lbl_civ.pack(fill="x")

        self.lbl_tip = tk.Label(self.detail_frame, text=COUNTERS[0], font=("Segoe UI", 8, "italic"), fg="#ff8a65", bg="#1a1d24", wraplength=325, justify="left", anchor="w", padx=6, pady=2)
        self.lbl_tip.pack(fill="x")

        lbl_keys = tk.Label(self.detail_frame, text="F7:Gọn | F8:Kéo | F9:Chạy | F11:Khắc chế | F12:Reset", font=("Consolas", 7), fg="#607d8b", bg="#121417")
        lbl_keys.pack(pady=1)

    def _on_key_event(self, event):
        if event.event_type != "down":
            return
        now = time.time()
        name = (event.name or "").lower()

        # Ghi nhận thao tác tính EAPM (loại bỏ phím điều khiển HUD)
        if name not in ("f7", "f8", "f9", "f11", "f12", "shift", "ctrl", "alt"):
            self.action_timestamps.append(now)

        # Theo dõi phím chọn Nhà chính (Tab hoặc H) để biết người chơi có đang đẻ dân đều không
        if name in ("tab", "h"):
            self.last_tc_press = now

    def _register_hooks(self):
        keyboard.unhook_all()
        keyboard.hook(self._on_key_event)
        keyboard.add_hotkey("f7", self.toggle_compact)
        keyboard.add_hotkey("f8", self.toggle_lock)
        keyboard.add_hotkey("f9", self.toggle_timer)
        keyboard.add_hotkey("f11", self.cycle_tip)
        keyboard.add_hotkey("f12", self.reset_timer)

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
            winsound.Beep(880, 100)
        else:
            winsound.Beep(440, 100)

    def cycle_tip(self):
        self.tip_idx = (self.tip_idx + 1) % len(COUNTERS)

    def reset_timer(self):
        self.running = False
        self.elapsed_real = 0.0
        self.last_step_idx = -1
        self.action_timestamps.clear()
        winsound.Beep(330, 120)

    def _update_loop(self):
        if not self.win.winfo_exists():
            return
        now = time.time()
        if self.running and self.last_tick is not None:
            self.elapsed_real += now - self.last_tick
            self.last_tick = now

        # Tính Live EAPM trong 60 giây gần nhất
        self.action_timestamps = [t for t in self.action_timestamps if now - t <= 60.0]
        live_eapm = len(self.action_timestamps)
        self.lbl_eapm.config(text=f" | EAPM:{live_eapm}")

        game_sec = int(self.elapsed_real * GAME_SPEED)
        mins, secs = divmod(game_sec, 60)
        status = "RUN" if self.running else "PAUSE(F9)"
        self.lbl_time.config(text=f"{mins:02d}:{secs:02d} [{status}]", fg="#00e676" if self.running else "#ff5252")

        # Cảnh báo theo thời gian thực nếu quá 28s không bấm phím TC (Tab/H) trước phút 30
        tc_idle_sec = now - self.last_tc_press
        if self.running and game_sec < 1800 and tc_idle_sec > 28:
            self.lbl_alert.config(text=f"⚠ {int(tc_idle_sec)}s chưa bấm Nhà chính! Bấm Tab -> Shift+Q")
            if not self.lbl_alert.winfo_ismapped():
                self.lbl_alert.pack(fill="x", padx=6, before=self.lbl_current)
            if now - self.last_tc_warn > 25:
                self.last_tc_warn = now
                self.voice.speak("Quên đẻ dân rồi!")
        else:
            if self.lbl_alert.winfo_ismapped():
                self.lbl_alert.pack_forget()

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
        if not self.compact_mode:
            if curr_idx + 1 < len(steps):
                next_t, next_txt, _ = steps[curr_idx + 1]
                nm, ns = divmod(next_t, 60)
                self.lbl_next.config(text=f"⏭ ({nm:02d}:{ns:02d}) {next_txt}")
            else:
                self.lbl_next.config(text="⏭ Hoàn tất kinh tế — Đẩy nhà!")
            self.lbl_tip.config(text=COUNTERS[self.tip_idx])

        self.win.after(250, self._update_loop)


class LauncherApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AoE2:DE Tactical Companion v2.0")
        self.root.geometry("420x320")
        self.root.configure(bg="#181b20")
        self.root.resizable(False, False)

        self.voice = VoiceEngine()
        self.hud = None
        self._build_launcher()

    def _build_launcher(self):
        tk.Label(self.root, text="AOE2:DE TACTICAL COMPANION v2.0", font=("Segoe UI", 12, "bold"), fg="#ffd54f", bg="#181b20").pack(pady=(15, 5))
        tk.Label(self.root, text="Theo dõi EAPM & Cảnh báo quên đẻ dân thời gian thực", font=("Segoe UI", 9), fg="#90a4ae", bg="#181b20").pack(pady=(0, 15))

        frame = tk.Frame(self.root, bg="#181b20", padx=25)
        frame.pack(fill="x")

        tk.Label(frame, text="1. Chọn Vị trí thi đấu:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_pos = ttk.Combobox(frame, values=list(STRATEGIES.keys()), state="readonly")
        self.cb_pos.current(0)
        self.cb_pos.pack(fill="x", pady=(3, 12))

        tk.Label(frame, text="2. Chọn Đế quốc của bạn:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_civ = ttk.Combobox(frame, values=list(CIV_BONUSES.keys()), state="readonly")
        self.cb_civ.current(0)
        self.cb_civ.pack(fill="x", pady=(3, 12))

        self.var_voice = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame, text="Bật Trợ lý Giọng nói nhắc việc & cảnh báo", variable=self.var_voice,
            font=("Segoe UI", 9), fg="#81c784", bg="#181b20", selectcolor="#263238",
            activebackground="#181b20", activeforeground="#81c784",
            command=lambda: setattr(self.voice, "enabled", self.var_voice.get())
        ).pack(anchor="w", pady=(0, 15))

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