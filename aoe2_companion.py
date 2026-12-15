import base64
import copy
import ctypes
from ctypes import wintypes
import json
import logging
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import List, Optional, TypedDict, cast
import tkinter as tk
from tkinter import messagebox, ttk
import winsound
import keyboard
import pyttsx3

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
GAME_SPEED = 1.7

DEFAULT_HOTKEYS = {
    "tc_train_primary": "tab",
    "tc_train_secondary": "h",
    "tc_queue_villager": "shift+q",
    "economy_prefix": "q",
    "economy_house": "q",
    "economy_lumber_camp": "e",
    "economy_mill": "w",
    "economy_farm": "a",
    "economy_mining_camp": "r",
    "economy_dock": "s",
    "economy_palisade_wall": "z",
    "military_prefix": "w",
    "military_barracks": "q",
    "military_archery_range": "w",
    "military_stable": "e",
    "military_siege_workshop": "r",
    "select_barracks": "ctrl+a",
    "select_archery_range": "ctrl+s",
    "select_stable": "ctrl+d",
    "select_siege_workshop": "ctrl+f",
    "select_blacksmith": "ctrl+b",
    "hud_compact": "f6",
    "hud_lock": "f7",
    "hud_cycle_tip": "f8",
    "hud_timer": "f9",
    "hud_reset_timer": "ctrl+f9",
    "call_help": "alt+f",
}


class HotkeyConfig(TypedDict):
    tc_train_primary: str
    tc_train_secondary: str
    tc_queue_villager: str
    economy_prefix: str
    economy_house: str
    economy_lumber_camp: str
    economy_mill: str
    economy_farm: str
    economy_mining_camp: str
    economy_dock: str
    economy_palisade_wall: str
    military_prefix: str
    military_barracks: str
    military_archery_range: str
    military_stable: str
    military_siege_workshop: str
    select_barracks: str
    select_archery_range: str
    select_stable: str
    select_siege_workshop: str
    select_blacksmith: str
    hud_compact: str
    hud_lock: str
    hud_cycle_tip: str
    hud_timer: str
    hud_reset_timer: str
    call_help: str
    hud_pos: Optional[List[int]]
    voice_name: str
    voice_rate: int


class VoiceOption(TypedDict):
    label: str
    name: str
    voice_id: str
    backend: str
    language: str


HOTKEY_FIELD_GROUPS = (
    ("Quản lý Nhà chính", (
        ("tc_train_primary", "Bơm dân — phím chính"),
        ("tc_train_secondary", "Bơm dân — phím phụ"),
        ("tc_queue_villager", "Xếp hàng dân — tổ hợp phím"),
    )),
    ("Xây dựng kinh tế", (
        ("economy_prefix", "Phím mở menu xây kinh tế"),
        ("economy_house", "Nhà E — phím thứ hai"),
        ("economy_lumber_camp", "Nhà gỗ — phím thứ hai"),
        ("economy_mill", "Mill — phím thứ hai"),
        ("economy_farm", "Ruộng — phím thứ hai"),
        ("economy_mining_camp", "Mỏ Vàng/Đá — phím thứ hai"),
        ("economy_dock", "Bến cảng — phím thứ hai"),
        ("economy_palisade_wall", "Tường gỗ — phím thứ hai"),
    )),
    ("Xây dựng nhà quân", (
        ("military_prefix", "Phím mở menu xây quân"),
        ("military_barracks", "Nhà lính — phím thứ hai"),
        ("military_archery_range", "Nhà cung — phím thứ hai"),
        ("military_stable", "Chuồng ngựa — phím thứ hai"),
        ("military_siege_workshop", "Xưởng công thành — phím thứ hai"),
    )),
    ("Chọn nhanh nhà quân", (
        ("select_barracks", "Nhà lính"),
        ("select_archery_range", "Nhà cung"),
        ("select_stable", "Chuồng ngựa"),
        ("select_siege_workshop", "Xưởng công thành"),
        ("select_blacksmith", "Lò rèn"),
    )),
    ("Điều khiển HUD", (
        ("hud_compact", "Thu gọn / mở rộng"),
        ("hud_lock", "Khóa / kéo HUD"),
        ("hud_cycle_tip", "Lật kịch bản phòng thủ"),
        ("hud_timer", "Chạy / tạm dừng đồng hồ"),
        ("hud_reset_timer", "Reset đồng hồ"),
        ("call_help", "Báo giao tranh / kịch bản"),
    )),
)

SEQUENCE_HOTKEYS = {
    "economy_prefix",
    "economy_house",
    "economy_lumber_camp",
    "economy_mill",
    "economy_farm",
    "economy_mining_camp",
    "economy_dock",
    "economy_palisade_wall",
    "military_prefix",
    "military_barracks",
    "military_archery_range",
    "military_stable",
    "military_siege_workshop",
}

CONFIG_DIRECTORY = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
CONFIG_PATH = CONFIG_DIRECTORY / "config.json"


def _validate_hud_position(position: object) -> Optional[List[int]]:
    if position is None:
        return None
    if (
        not isinstance(position, (list, tuple))
        or len(position) != 2
        or any(type(coordinate) is not int for coordinate in position)
    ):
        raise ValueError("hud_pos phải là null hoặc cặp tọa độ số nguyên [x, y].")
    return list(position)


def _position_geometry(x: int, y: int) -> str:
    return f"{x:+d}{y:+d}"


def _validate_hotkey_binding(name, binding):
    if not isinstance(binding, str) or not binding.strip():
        raise ValueError(f"Phím tắt '{name}' phải là chuỗi không rỗng.")

    binding = binding.strip().lower()
    if "," in binding:
        raise ValueError(f"'{name}' chỉ hỗ trợ một tổ hợp phím, không hỗ trợ chuỗi tổ hợp.")
    parts = binding.split("+")
    modifiers = parts[:-1]
    key = parts[-1]
    allowed_modifiers = {"ctrl", "alt", "shift"}
    if key in allowed_modifiers:
        raise ValueError(f"'{name}' phải gồm ít nhất một phím không phải modifier.")
    if len(modifiers) != len(set(modifiers)) or not set(modifiers) <= allowed_modifiers:
        raise ValueError(f"'{name}' chỉ hỗ trợ các modifier Ctrl, Alt và Shift.")
    binding = "+".join(sorted(modifiers) + [key])
    if name in SEQUENCE_HOTKEYS and "+" in binding:
        raise ValueError(f"'{name}' cần một phím đơn vì là một phần của chuỗi xây dựng.")

    try:
        parsed = keyboard.parse_hotkey(binding)
    except (KeyError, ValueError) as error:
        raise ValueError(f"Phím tắt '{name}' không hợp lệ: {binding}") from error
    if not parsed:
        raise ValueError(f"Phím tắt '{name}' không hợp lệ: {binding}")
    return binding


def validate_hotkey_config(config: object) -> HotkeyConfig:
    if not isinstance(config, dict):
        raise ValueError("config.json phải chứa một đối tượng JSON.")

    config_keys = set(DEFAULT_HOTKEYS) | {"hud_pos", "voice_name", "voice_rate"}
    missing = config_keys - set(config)
    extra = set(config) - config_keys
    if missing or extra:
        raise ValueError(
            f"config.json thiếu khóa {sorted(missing)} hoặc có khóa lạ {sorted(extra)}."
        )

    validated = {
        name: _validate_hotkey_binding(name, config[name])
        for name in DEFAULT_HOTKEYS
    }
    voice_name = config["voice_name"]
    voice_rate = config["voice_rate"]
    if not isinstance(voice_name, str):
        raise ValueError("voice_name phải là chuỗi.")
    if type(voice_rate) is not int or not 140 <= voice_rate <= 220:
        raise ValueError("voice_rate phải là số nguyên từ 140 đến 220.")

    for fields, description in (
        (("economy_house", "economy_lumber_camp", "economy_mill", "economy_farm",
          "economy_mining_camp", "economy_dock", "economy_palisade_wall"),
         "Phím xây kinh tế phải khác nhau"),
        (("military_barracks", "military_archery_range", "military_stable",
          "military_siege_workshop"),
         "Phím xây nhà quân phải khác nhau"),
    ):
        values = [validated[field] for field in fields]
        if len(values) != len(set(values)):
            raise ValueError(f"{description}.")

    if validated["economy_prefix"] == validated["military_prefix"]:
        raise ValueError("Phím mở menu kinh tế và menu quân phải khác nhau.")

    exclusive_fields = (
        "tc_train_primary", "tc_train_secondary",
        "tc_queue_villager",
        "select_barracks", "select_archery_range", "select_stable",
        "select_siege_workshop", "select_blacksmith",
        "hud_compact", "hud_lock", "hud_cycle_tip", "hud_timer",
        "hud_reset_timer", "call_help",
    )
    exclusive_values = [validated[field] for field in exclusive_fields]
    if len(exclusive_values) != len(set(exclusive_values)):
        raise ValueError("Các phím tắt độc lập phải khác nhau để tránh xung đột.")
    sequence_values = [validated[field] for field in SEQUENCE_HOTKEYS]
    if set(exclusive_values) & set(sequence_values):
        raise ValueError("Phím tắt độc lập không được trùng với phím trong chuỗi xây dựng.")
    return cast(
        HotkeyConfig,
        {
            **validated,
            "hud_pos": _validate_hud_position(config["hud_pos"]),
            "voice_name": voice_name,
            "voice_rate": voice_rate,
        },
    )


def save_hotkey_config(config: object, path=CONFIG_PATH) -> None:
    validated = validate_hotkey_config(config)
    Path(path).write_text(
        json.dumps(validated, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_hotkey_config(path=CONFIG_PATH) -> HotkeyConfig:
    path = Path(path)
    if not path.exists():
        defaults = {
            **DEFAULT_HOTKEYS,
            "hud_pos": None,
            "voice_name": "",
            "voice_rate": 185,
        }
        save_hotkey_config(defaults, path)
        return validate_hotkey_config(defaults)

    config = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(config, dict):
        config.setdefault("hud_pos", None)
        config.setdefault("voice_name", "")
        config.setdefault("voice_rate", 185)
    return validate_hotkey_config(config)


# 1. CƠ SỞ DỮ LIỆU CÔNG NGHỆ & LỢI THẾ CHUYÊN BIỆT VĂN MINH
CIV_PROFILES = {
    "Tây Ban Nha (Spanish)": {
        "passive": "Lò rèn 0 Vàng | Thợ xây nhanh +30% | Dân nhận +20 Vàng mỗi công nghệ.",
        "special_alerts": [
            (600, "Dân 30: Cắt ngay 5 dân đào 650 Đá để dựng Lâu đài đầu Đời 3!", "Cắt năm dân đào sáu trăm năm mươi đá."),
            (720, "Chạm Đời 2: Bấm toàn bộ nâng cấp Lò rèn (tốn 0 Vàng)!", "Nâng cấp lò rèn không tốn vàng ngay."),
            (1020, "Đời 3: Dựng Lâu đài đẻ Conquistador. Conquistador/lính thuốc súng KHÔNG hưởng sát thương hoặc tầm bắn từ Fletching/Bodkin Arrow/Bracer; ưu tiên Giáp cung, Bloodlines, Husbandry và Ballistics.", "Conquistador và lính thuốc súng KHÔNG hưởng sát thương hoặc tầm bắn từ nâng cấp cung. Ưu tiên Giáp cung, Bloodlines, Husbandry và Ballistics."),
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

MAP_STRATEGIES = {
    "Đấu trường (Arena)": {
        "common": [
            (0, "Arena: Bỏ qua Small Wall và lính Đời 2; tập trung Fast Castle.", "Đấu trường: bỏ qua tường nhỏ và lính đời hai."),
            (470, "Lên Đời 2: Không cần nâng Loom trước khi bấm lên đời.", "Không cần nâng Loom trước khi lên đời hai."),
            (740, "Ưu tiên lên Đời 3 để bắt đầu chiến thuật Fast Castle.", "Chuẩn bị lên đời ba và triển khai Fast Castle."),
        ],
        "POCKET (Trong cánh - Fast Castle)": [
            (900, "Đời 3 Arena Pocket: Boom 3-4 TC, giữ nhịp dân hướng tới 125 dân.", "Arena Pocket: boom ba đến bốn nhà chính, lên một trăm hai mươi lăm dân."),
        ],
        "FLANK (Ngoài cánh - Thủ & Phản công)": [
            (900, "Đời 3 Arena Flank: Dựng Chùa gom Di vật hoặc dựng Lâu đài ép cổng địch.", "Arena Flank: lấy di vật bằng Chùa hoặc dựng Lâu đài ép cổng địch."),
        ],
    },
    "Rừng tối tăm (Black Forest)": {
        "common": [
            (0, "Black Forest: Cắt dân ra giữa map, dựng tường gỗ khóa các khe rừng.", "Rừng tối: đưa dân ra giữa bản đồ và khóa khe rừng bằng tường gỗ."),
            (900, "Đời 3: Boom 4 TC, duy trì kinh tế hướng tới 135 dân.", "Đời ba: boom bốn nhà chính, hướng tới một trăm ba mươi lăm dân."),
            (1680, "Phút 28: Cảnh giác Onager chặt rừng đánh bọc hậu; ưu tiên quân giữ khe hẹp.", "Phút hai mươi tám: đề phòng Onager chặt rừng, giữ quân ở khe hẹp."),
        ],
    },
    "Du mục (Nomad)": {
        "common": [
            (0, "Nomad: Dựng TC gần gỗ/vàng; cắt 1 dân ra bờ biển xây Bến cảng và đẻ 4-6 Thuyền cá.", "Du mục: dựng nhà chính gần gỗ vàng, đưa một dân ra biển xây Bến cảng và đẻ bốn đến sáu thuyền cá."),
            (900, "Lên Đời 3: Dựng Lâu đài thủ nhà, xả quân đặc chủng của Văn minh.", "Đời ba: dựng Lâu đài thủ nhà và sản xuất quân đặc chủng."),
        ],
    },
}

ENEMY_COUNTERS = {
    "Franks": "Halberdier + Monk khắc Knight",
    "Britons (Anh)": "Skirmisher + Ram áp sát Longbow",
    "Mongols (Mông Cổ)": "Halberdier + Skirmisher vs Mangudai",
    "Khmer": "Arbalester/Monk; Halberdier vs voi",
    "Tây Ban Nha (Spanish)": "Skirmisher + Camel vs Conquistador",
    "Romans (La Mã)": "Hand Cannoneer + Siege vs Legionary",
    "Bohemians": "Kỵ binh + Bombard Cannon vs Hussite Wagon",
    "Burgundians": "Halberdier + Monk vs Cavalier",
    "Không xác định": "Pikeman vs cavalry; Skirmisher vs archer",
}


def build_strategy_timeline(map_name, strategy_name, civ_name):
    map_strategy = MAP_STRATEGIES[map_name]
    steps = list(map_strategy["common"])
    steps.extend(map_strategy.get(strategy_name, []))

    if civ_name.startswith("Franks"):
        steps.append((
            610,
            "Đầu Đời 2: Nâng Rìu gỗ (Double-Bit Axe) trước khi đóng nhiều ruộng.",
            "Đầu đời hai, nâng rìu gỗ trước khi đóng nhiều ruộng.",
        ))
    else:
        steps.append((
            610,
            "Đầu Đời 2: Nâng Rìu gỗ + Cổ ngựa (Horse Collar) trước khi đóng nhiều ruộng.",
            "Đầu đời hai, nâng rìu gỗ và cổ ngựa trước khi đóng nhiều ruộng.",
        ))
    steps.extend((
        (
            870,
            "Khoảng phút 14-15: Nâng Xe cút kít (Wheelbarrow).",
            "Khoảng phút mười bốn đến mười lăm, nâng xe cút kít.",
        ),
        (
            960,
            "Đầu Đời 3: Nâng Cưa gỗ (Bow Saw) + Cày nặng (Heavy Plow).",
            "Đầu đời ba, nâng cưa gỗ và cày nặng.",
        ),
    ))
    return sorted(steps, key=lambda step: step[0])


def build_plan_preview(map_name, strategy_name, civ_name):
    steps = [
        (game_sec, text)
        for game_sec, text, _ in build_strategy_timeline(
            map_name, strategy_name, civ_name
        )
    ]
    steps.extend(
        (game_sec, text)
        for game_sec, text, _ in CIV_PROFILES[civ_name]["special_alerts"]
    )
    return sorted(steps, key=lambda step: step[0])


# 3. KỊCH BẢN PHÒNG THỦ & TÀN CUỘC (BẤM F8 ĐỂ LẬT NHANH)
DEFENSE_SCENARIOS = [
    "Kịch bản phòng thủ: Bình thường — Bấm Tab->Shift+Q giữ nhịp dân.",
    "ĐỊCH ĐÁNH CỰC SỚM (Phút 8-11): Bịt móng Nhà E (Quick Wall) + Nâng Loom lấy 6 dân đập lại!",
    "ĐỊCH ĐÁNH ĐỜI 2 (Phút 11-15): Đẻ Giáo trị Ngựa / Ném lao trị Cung + Cắm Chòi canh mỏ vàng + Alt+F gọi cánh!",
    "ĐỊCH FAST CASTLE (Phút 17-22): Nâng Tường đá + Đẻ 6-8 Giáo (Pikeman) + Xây Chùa đẻ 2 Thầy tu thu phục Knight!",
    "GẶP BÃI GÀ / HẾT THỊT: Gà xa TC -> xây Mill ăn xong đóng 4 ruộng quanh Mill.",
    "TÀN CUỘC HẾT VÀNG: Chạy 40 Xe thồ + Bán Thực/Gỗ + Spam bộ ba Trash (Halberdier + Skirmisher + Hussar).",
]


class VoiceEngine:
    def __init__(self, voice_name="", voice_rate=185):
        self.enabled = True
        self._speech_queue = queue.Queue()
        self._queue_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._closed = False
        self._voices_ready = threading.Event()
        self._voices = []
        self._selected_voice = None
        self._requested_voice_name = voice_name
        self._voice_rate = voice_rate
        self.discovery_error = ""
        self._worker = threading.Thread(target=self._run_speech, daemon=True)
        self._worker.start()

    @property
    def voices_ready(self):
        return self._voices_ready.is_set()

    @property
    def selected_voice_name(self):
        with self._state_lock:
            return self._selected_voice["label"] if self._selected_voice else ""

    @property
    def has_vietnamese_voice(self):
        with self._state_lock:
            return any(
                self._voice_matches_vietnamese(voice)
                for voice in self._voices
            )

    @property
    def voice_rate(self):
        with self._state_lock:
            return self._voice_rate

    def get_voice_options(self):
        with self._state_lock:
            return copy.deepcopy(self._voices)

    def set_voice(self, label):
        with self._state_lock:
            selected = next(
                (voice for voice in self._voices if voice["label"] == label),
                None,
            )
            if selected is None:
                raise ValueError(f"Không tìm thấy giọng đọc: {label}")
            self._selected_voice = selected

    def set_rate(self, rate):
        if type(rate) is not int or not 140 <= rate <= 220:
            raise ValueError("Tốc độ đọc phải là số nguyên từ 140 đến 220.")
        with self._state_lock:
            self._voice_rate = rate

    def speak(self, text, force=False):
        if not self.enabled and not force:
            return
        with self._queue_lock:
            if not self._closed:
                self._speech_queue.put(text)

    @staticmethod
    def _voice_matches_vietnamese(voice):
        searchable = " ".join(
            (voice["name"], voice["voice_id"], voice["language"])
        )
        return (
            "vietnam" in searchable.lower()
            or "vi-vn" in searchable.lower()
            or re.search(r"\ban\b", voice["name"], re.IGNORECASE) is not None
        )

    @staticmethod
    def _run_powershell(script, timeout=30):
        script = (
            "[Console]::OutputEncoding = New-Object "
            "System.Text.UTF8Encoding($false)\n" + script
        )
        encoded_script = base64.b64encode(
            script.encode("utf-16le")
        ).decode("ascii")
        result = subprocess.run(
            [
                "powershell.exe", "-NoProfile", "-NonInteractive",
                "-EncodedCommand", encoded_script,
            ],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode:
            raise RuntimeError(
                result.stderr.strip() or "PowerShell không thực thi được."
            )
        return result.stdout.strip()

    @staticmethod
    def _sapi_voice_options(engine):
        options = []
        for voice in engine.getProperty("voices") or []:
            name = str(getattr(voice, "name", "") or "")
            voice_id = str(getattr(voice, "id", "") or name)
            languages = getattr(voice, "languages", []) or []
            language_tags = []
            for language in languages:
                if isinstance(language, bytes):
                    language = language.decode("utf-8", errors="ignore")
                language_tags.append(str(language).strip("\x05"))
            options.append({
                "label": f"{name} — SAPI5",
                "name": name,
                "voice_id": voice_id,
                "backend": "SAPI5",
                "language": ", ".join(language_tags),
            })
        return options

    @classmethod
    def _onecore_voice_options(cls):
        script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$voiceType = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows, ContentType=WindowsRuntime]
$voices = @($voiceType::AllVoices | ForEach-Object {
    [PSCustomObject]@{
        name = [string]$_.DisplayName
        id = [string]$_.Id
        language = [string]$_.Language
    }
})
ConvertTo-Json -InputObject $voices -Compress
"""
        output = cls._run_powershell(script)
        records = json.loads(output) if output else []
        if isinstance(records, dict):
            records = [records]
        if not isinstance(records, list):
            raise RuntimeError("OneCore trả về danh sách giọng đọc không hợp lệ.")
        options = []
        for record in records:
            if not isinstance(record, dict) or not all(
                key in record for key in ("name", "id")
            ):
                continue
            options.append({
                "label": f"{record['name']} — Windows OneCore",
                "name": record["name"],
                "voice_id": record["id"],
                "backend": "Windows OneCore",
                "language": record.get("language", ""),
            })
        return options

    def _publish_voice_options(self, voices, errors):
        with self._state_lock:
            self._voices = voices
            selected = next(
                (
                    voice for voice in voices
                    if voice["label"] == self._requested_voice_name
                ),
                None,
            )
            if selected is None:
                selected = next(
                    (
                        voice for voice in voices
                        if self._voice_matches_vietnamese(voice)
                    ),
                    None,
                )
            self._selected_voice = selected or (voices[0] if voices else None)
            self.discovery_error = "; ".join(errors)

    def _speak_onecore(self, voice_id, text, rate):
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
            audio_path = Path(audio_file.name)

        payload = base64.b64encode(
            json.dumps({
                "voice_id": voice_id,
                "text": text,
                "rate": rate,
                "path": str(audio_path),
            }, ensure_ascii=False).encode("utf-8")
        ).decode("ascii")
        script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$payloadText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('_PAYLOAD_B64_'))
$payload = $payloadText | ConvertFrom-Json
$voiceType = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows, ContentType=WindowsRuntime]
$streamType = [Windows.Media.SpeechSynthesis.SpeechSynthesisStream, Windows, ContentType=WindowsRuntime]
$synth = [Activator]::CreateInstance($voiceType)
try {
    $voice = $voiceType::AllVoices | Where-Object { $_.Id -eq $payload.voice_id } | Select-Object -First 1
    if (-not $voice) { throw "OneCore voice was not found: $($payload.voice_id)" }
    $synth.Voice = $voice
    $synth.Options.SpeakingRate = [Math]::Max(0.5, [Math]::Min(2.0, [double]$payload.rate / 185.0))
    $operation = $synth.SynthesizeTextToStreamAsync([string]$payload.text)
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object {
            $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
            $_.GetParameters().Count -eq 1 -and
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
        } | Select-Object -First 1
    if (-not $asTask) { throw 'WinRT asynchronous bridge was not found.' }
    $task = $asTask.MakeGenericMethod($streamType).Invoke($null, [object[]]@($operation))
    $speechStream = $task.GetAwaiter().GetResult()
    $managedStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStream($speechStream)
    $file = [System.IO.File]::Create([string]$payload.path)
    try { $managedStream.CopyTo($file) }
    finally {
        $file.Dispose()
        $managedStream.Dispose()
    }
}
finally { $synth.Dispose() }
"""
        script = script.replace("_PAYLOAD_B64_", payload)
        try:
            self._run_powershell(script)
            if not audio_path.exists() or audio_path.stat().st_size == 0:
                raise RuntimeError("OneCore không tạo được tệp âm thanh.")
            winsound.PlaySound(str(audio_path), winsound.SND_FILENAME)
        finally:
            try:
                audio_path.unlink()
            except FileNotFoundError:
                pass

    def _run_speech(self):
        engine = None
        errors = []
        voices = []
        try:
            engine = pyttsx3.init()
            voices.extend(self._sapi_voice_options(engine))
        except Exception as error:
            errors.append(f"SAPI5: {error}")
            logging.exception("Could not initialize SAPI5 voice discovery")

        if not any(self._voice_matches_vietnamese(voice) for voice in voices):
            try:
                voices.extend(self._onecore_voice_options())
            except (
                OSError, RuntimeError, subprocess.SubprocessError,
                json.JSONDecodeError,
            ) as error:
                errors.append(f"Windows OneCore: {error}")
                logging.exception("Could not discover Windows OneCore voices")

        self._publish_voice_options(voices, errors)
        self._voices_ready.set()

        while True:
            text = self._speech_queue.get()
            try:
                if text is None:
                    return
                with self._state_lock:
                    voice = copy.deepcopy(self._selected_voice)
                    rate = self._voice_rate
                if voice is None:
                    logging.error("No available offline speech voice is selected")
                elif voice["backend"] == "Windows OneCore":
                    self._speak_onecore(voice["voice_id"], text, rate)
                elif engine is not None:
                    engine.setProperty("voice", voice["voice_id"])
                    engine.setProperty("rate", rate)
                    engine.say(text)
                    engine.runAndWait()
                else:
                    raise RuntimeError("SAPI5 speech engine is unavailable.")
            except Exception:
                logging.exception("Voice engine failed while speaking")
            finally:
                self._speech_queue.task_done()

    def close(self):
        with self._queue_lock:
            if self._closed:
                return
            self._closed = True
            self._speech_queue.put(None)


class TacticalOverlay:
    def __init__(
        self, master, strategy_name, civ_name, voice_engine,
        map_name="Đấu trường (Arena)", enemy_civ="Không xác định"
    ):
        self.hotkeys = load_hotkey_config()
        self.win = tk.Toplevel(master)
        position_name = strategy_name.split(" (", 1)[0]
        self.win.title(f"AoE2 HUD v1.5 | {map_name} | {position_name} | {civ_name}")
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.88)
        self.win.configure(bg="#121417")
        x, y = self.hotkeys["hud_pos"] or (15, 85)
        self.win.geometry(_position_geometry(x, y))

        self.strategy_name = strategy_name
        self.civ_name = civ_name
        self.map_name = map_name
        self.enemy_civ = enemy_civ
        self.voice = voice_engine
        self._key_hook_handle = None
        self._hotkey_handles = []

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
        self.docks_built = 0
        self.forest_walls_built = 0
        self.first_military_time = None
        self.has_blacksmith = False
        self.last_tc_press = time.time()
        self.last_tc_warn = 0.0
        self.live_feedback = (
            f"Chờ bấm {self.hotkeys['hud_timer'].upper()} để bắt đầu theo dõi thao tác tay..."
        )

        self._build_ui()
        self._bind_drag()
        self.win.update_idletasks()
        self.set_click_through(True)
        self._register_hooks()
        self._update_loop()

    def set_click_through(self, enable):
        user32 = ctypes.windll.user32
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = [
            wintypes.HWND, ctypes.c_int, ctypes.c_long
        ]
        user32.SetWindowLongW.restype = ctypes.c_long

        window_handle = wintypes.HWND(self.win.winfo_id())
        hwnd = user32.GetParent(window_handle) or window_handle
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enable:
            new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            new_style = (style | WS_EX_LAYERED) & ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)

    def _bind_drag(self):
        self.win.bind("<ButtonPress-1>", lambda e: setattr(self, "_drag_x", e.x) or setattr(self, "_drag_y", e.y))
        self.win.bind("<B1-Motion>", self._on_move)

    def _on_move(self, event):
        if not self.locked:
            x = self.win.winfo_x() + (event.x - self._drag_x)
            y = self.win.winfo_y() + (event.y - self._drag_y)
            self.win.geometry(_position_geometry(x, y))

    def _build_ui(self):
        self.header = tk.Frame(self.win, bg="#1e2229", pady=2, padx=6)
        self.header.pack(fill="x")

        self.lbl_time = tk.Label(
            self.header,
            text=f"00:00 [{self.hotkeys['hud_timer'].upper()}]",
            font=("Consolas", 9, "bold"), fg="#ff5252", bg="#1e2229"
        )
        self.lbl_time.pack(side="left")

        self.lbl_eapm = tk.Label(self.header, text=" | EAPM:0", font=("Consolas", 8, "bold"), fg="#4fc3f7", bg="#1e2229")
        self.lbl_eapm.pack(side="left")

        self.lbl_lock = tk.Label(self.header, text="🔒", font=("Segoe UI", 8), fg="#90a4ae", bg="#1e2229", padx=4)
        self.lbl_lock.pack(side="left")

        position_name = self.strategy_name.split(" (", 1)[0]
        self.lbl_context = tk.Label(
            self.header,
            text=f"{self.map_name} | {position_name} | {self.civ_name}",
            font=("Segoe UI", 8, "bold"), fg="#ffd54f", bg="#1e2229",
            justify="right", wraplength=420
        )
        self.lbl_context.pack(side="right")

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

        self.lbl_counter = tk.Label(
            self.detail_frame,
            text=self._counter_text(),
            font=("Segoe UI", 8, "bold"), fg="#ffcc80", bg="#161b22",
            anchor="w", padx=6, pady=2, wraplength=430, justify="left"
        )
        self.lbl_counter.pack(fill="x")

        # Gợi ý công nghệ chuyên biệt của Văn minh
        self.lbl_civ = tk.Label(
            self.detail_frame, text=f"★ {CIV_PROFILES[self.civ_name]['passive']}",
            font=("Segoe UI", 8, "bold"), fg="#81c784", bg="#161b22", wraplength=340, justify="left", anchor="w", padx=6, pady=2
        )
        self.lbl_civ.pack(fill="x")

        # Kịch bản đối phó
        self.lbl_tip = tk.Label(self.detail_frame, text=DEFENSE_SCENARIOS[0], font=("Segoe UI", 8, "italic"), fg="#ff8a65", bg="#1a1d24", wraplength=340, justify="left", anchor="w", padx=6, pady=2)
        self.lbl_tip.pack(fill="x")

        self.lbl_keys = tk.Label(
            self.detail_frame,
            text=self._shortcut_help_text(),
            font=("Consolas", 7), fg="#607d8b", bg="#121417", wraplength=340
        )
        self.lbl_keys.pack(pady=1)

    def _shortcut_help_text(self):
        return (
            f"{self.hotkeys['hud_compact'].upper()}:Gọn | "
            f"{self.hotkeys['hud_lock'].upper()}:Kéo | "
            f"{self.hotkeys['hud_cycle_tip'].upper()}:Thủ | "
            f"{self.hotkeys['hud_timer'].upper()}:Chạy | "
            f"{self.hotkeys['call_help'].upper()}:Kịch bản | "
            f"{self.hotkeys['hud_reset_timer'].upper()}:Reset"
        )

    def _render_hotkeys(self, text):
        replacements = {
            "ctrl+f9": self.hotkeys["hud_reset_timer"].upper(),
            "ctrl+a": self.hotkeys["select_barracks"].upper(),
            "ctrl+s": self.hotkeys["select_archery_range"].upper(),
            "ctrl+d": self.hotkeys["select_stable"].upper(),
            "ctrl+f": self.hotkeys["select_siege_workshop"].upper(),
            "ctrl+b": self.hotkeys["select_blacksmith"].upper(),
            "q->q": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_house']}".upper(),
            "q->e": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_lumber_camp']}".upper(),
            "q->w": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_mill']}".upper(),
            "q->a": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_farm']}".upper(),
            "q->r": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_mining_camp']}".upper(),
            "q->s": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_dock']}".upper(),
            "q->z": f"{self.hotkeys['economy_prefix']}->{self.hotkeys['economy_palisade_wall']}".upper(),
            "w->q": f"{self.hotkeys['military_prefix']}->{self.hotkeys['military_barracks']}".upper(),
            "w->w": f"{self.hotkeys['military_prefix']}->{self.hotkeys['military_archery_range']}".upper(),
            "w->e": f"{self.hotkeys['military_prefix']}->{self.hotkeys['military_stable']}".upper(),
            "w->r": f"{self.hotkeys['military_prefix']}->{self.hotkeys['military_siege_workshop']}".upper(),
            "tab": self.hotkeys["tc_train_primary"].upper(),
            "shift+q": self.hotkeys["tc_queue_villager"].upper(),
            "alt+f": self.hotkeys["call_help"].upper(),
            "f6": self.hotkeys["hud_compact"].upper(),
            "f7": self.hotkeys["hud_lock"].upper(),
            "f8": self.hotkeys["hud_cycle_tip"].upper(),
            "f9": self.hotkeys["hud_timer"].upper(),
        }
        pattern = re.compile(
            r"(?<!\w)(?:"
            + "|".join(re.escape(key) for key in sorted(replacements, key=len, reverse=True))
            + r")(?!\w)",
            re.IGNORECASE,
        )
        return pattern.sub(lambda match: replacements[match.group().lower()], text)

    def _tc_train_reminder(self):
        return (
            f"{self.hotkeys['tc_train_primary'].upper()} -> "
            f"{self.hotkeys['tc_queue_villager'].upper()}"
        )

    def _counter_text(self):
        enemy_name = self.enemy_civ.split(" (", 1)[0]
        return f"Khắc chế {enemy_name}: {ENEMY_COUNTERS[self.enemy_civ]}"

    def set_enemy_civ(self, enemy_civ):
        self.enemy_civ = enemy_civ
        self.lbl_counter.config(text=self._counter_text())

    def _matches_hotkey(self, binding, name):
        parts = binding.split("+")
        if name != parts[-1]:
            return False

        modifiers = set(self.held_modifiers)
        for modifier in ("ctrl", "alt", "shift"):
            if keyboard.is_pressed(modifier):
                modifiers.add(modifier)
            else:
                modifiers.discard(modifier)
        self.held_modifiers = modifiers
        return modifiers == set(parts[:-1])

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
        hud_hotkeys = (
            "hud_compact", "hud_lock", "hud_cycle_tip",
            "hud_timer", "hud_reset_timer",
        )
        is_hud_hotkey = any(
            self._matches_hotkey(self.hotkeys[key], name)
            for key in hud_hotkeys
        )

        if not is_hud_hotkey:
            self.action_timestamps.append(now)

        if any(
            self._matches_hotkey(self.hotkeys[key], name)
            for key in ("tc_train_primary", "tc_train_secondary", "tc_queue_villager")
        ):
            self.last_tc_press = now

        if is_hud_hotkey:
            self.last_key = ""
            self.last_key_time = now
            return

        if not self.running:
            self.last_key = name
            self.last_key_time = now
            return

        if self._matches_hotkey(self.hotkeys["call_help"], name):
            self.tip_idx = self._defense_scenario_for_time(self.elapsed_real * GAME_SPEED)
            self.live_feedback = (
                f"{self.hotkeys['call_help'].upper()}: Đã chọn kịch bản theo thời gian | "
                f"Giữ nhịp dân: {self._tc_train_reminder()}"
            )
            self.voice.speak(
                f"Giữ nhịp đẻ dân. Bấm {self.hotkeys['tc_train_primary']} "
                f"rồi {self.hotkeys['tc_queue_villager']}."
            )
            self.last_key = ""
            self.last_key_time = now
            return

        select_hotkeys = (
            ("select_barracks", "barracks"),
            ("select_archery_range", "archery_range"),
            ("select_stable", "stable"),
            ("select_siege_workshop", "siege_workshop"),
            ("select_blacksmith", "blacksmith"),
        )
        selected_building = next(
            (
                building for key, building in select_hotkeys
                if self._matches_hotkey(self.hotkeys[key], name)
            ),
            None,
        )
        if selected_building:
            if selected_building == "blacksmith":
                self.has_blacksmith = True
            self._report_military_action(selected_building, "Đã chọn")
            self.last_key = ""
            self.last_key_time = now
            return

        if self.held_modifiers:
            self.last_key = ""
            self.last_key_time = now
            return

        # Nhận diện chuỗi phím xây nhà dân sự và quân sự trong vòng 1.5 giây.
        if (now - self.last_key_time) <= 1.5:
            if self.last_key == self.hotkeys["economy_prefix"]:
                economy_actions = (
                    ("economy_house", "house"),
                    ("economy_lumber_camp", "lumber_camp"),
                    ("economy_mill", "mill"),
                    ("economy_farm", "farm"),
                    ("economy_mining_camp", "mining_camp"),
                    ("economy_dock", "dock"),
                    ("economy_palisade_wall", "palisade_wall"),
                )
                action = next(
                    (action for key, action in economy_actions if name == self.hotkeys[key]),
                    None,
                )
                sequence = f"{self.hotkeys['economy_prefix'].upper()}->{name.upper()}"
                if action == "house":
                    self.houses_built += 1
                    self.live_feedback = f"Tay bấm {sequence}: Đã đặt ~{self.houses_built} Nhà E | Tiếp: Đẻ dân & gom thực"
                elif action == "lumber_camp":
                    self.has_lumber = True
                    self.live_feedback = f"Tay bấm {sequence}: Đã đặt Nhà gỗ | Tiếp: Đủ 4 dân gỗ -> Dân 11 câu Heo"
                elif action == "mill":
                    self.has_mill = True
                    self.live_feedback = f"Tay bấm {sequence}: Đã đặt Nhà quả (Mill) | Tiếp: Đủ 4 dân quả"
                elif action == "farm":
                    self.farms_built += 1
                    self.live_feedback = f"Tay bấm {sequence}: Đã đặt ~{self.farms_built}/16 Ruộng | Tiếp: Cứ 60 gỗ đóng tiếp"
                elif action == "mining_camp":
                    self.live_feedback = f"Tay bấm {sequence}: Đã đặt Mỏ Vàng/Đá | Tiếp: Giữ đều dân khai thác"
                elif action == "dock" and self.map_name == "Du mục (Nomad)":
                    self.docks_built += 1
                    self.live_feedback = (
                        f"Tay bấm {sequence}: Đã ghi nhận Bến cảng #{self.docks_built} | "
                        "Tiếp: Đẻ đủ 4-6 Thuyền cá"
                    )
                    self.voice.speak("Đã ghi nhận Bến cảng. Hãy đẻ bốn đến sáu thuyền cá.")
                elif (
                    action == "palisade_wall"
                    and self.map_name == "Rừng tối tăm (Black Forest)"
                    and int(self.elapsed_real * GAME_SPEED) < 180
                ):
                    self.forest_walls_built += 1
                    self.live_feedback = (
                        f"Tay bấm {sequence}: Đã ghi nhận tường gỗ #{self.forest_walls_built} | "
                        "Kiểm tra đã khóa kín khe rừng"
                    )
                    self.voice.speak("Đã ghi nhận tường gỗ. Kiểm tra đã khóa kín khe rừng.")
            elif self.last_key == self.hotkeys["military_prefix"]:
                military_actions = (
                    ("military_barracks", "barracks"),
                    ("military_archery_range", "archery_range"),
                    ("military_stable", "stable"),
                    ("military_siege_workshop", "siege_workshop"),
                )
                building = next(
                    (
                        building for key, building in military_actions
                        if name == self.hotkeys[key]
                    ),
                    None,
                )
                if building:
                    if self.first_military_time is None:
                        self.first_military_time = self.elapsed_real
                    self._report_military_action(building, "Đã đặt")
                    sequence = f"{self.hotkeys['military_prefix'].upper()}->{name.upper()}"
                    self.live_feedback = f"{sequence}: {self.live_feedback}"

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
            if self.civ_name.startswith("Tây Ban Nha"):
                guidance = "Conquistador/thuốc súng không hưởng Fletching, Bodkin Arrow hay Bracer; ưu tiên Giáp cung, Bloodlines, Husbandry."
            elif self.civ_name.startswith("Britons"):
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
                guidance = "Lò rèn 0 Vàng; ưu tiên Giáp cung, Bloodlines, Husbandry, Ballistics. Thuốc súng không hưởng Fletching/Bodkin/Bracer."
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

    def _strategy_steps(self):
        return build_strategy_timeline(
            self.map_name, self.strategy_name, self.civ_name
        )

    def _register_hooks(self):
        self._key_hook_handle = keyboard.hook(self._on_key_event)
        try:
            self._register_global_hotkeys()
        except Exception:
            keyboard.unhook(self._key_hook_handle)
            self._key_hook_handle = None
            raise

    def _register_global_hotkeys(self):
        self._unregister_global_hotkeys()
        callbacks = (
            ("hud_compact", self.toggle_compact),
            ("hud_lock", self.toggle_lock),
            ("hud_cycle_tip", self.cycle_tip),
            ("hud_timer", self.toggle_timer),
            ("hud_reset_timer", self.reset_timer),
        )
        try:
            for key, callback in callbacks:
                self._hotkey_handles.append(
                    keyboard.add_hotkey(self.hotkeys[key], callback)
                )
        except Exception:
            self._unregister_global_hotkeys()
            raise

    def _unregister_global_hotkeys(self):
        for handle in self._hotkey_handles:
            keyboard.remove_hotkey(handle)
        self._hotkey_handles.clear()

    def suspend_input_tracking(self):
        self._unregister_global_hotkeys()
        if self._key_hook_handle is not None:
            keyboard.unhook(self._key_hook_handle)
            self._key_hook_handle = None

    def resume_input_tracking(self, hotkeys):
        self.hotkeys = validate_hotkey_config(hotkeys)
        self.lbl_keys.config(text=self._shortcut_help_text())
        added_hook = self._key_hook_handle is None
        if added_hook:
            self._key_hook_handle = keyboard.hook(self._on_key_event)
        try:
            self._register_global_hotkeys()
        except Exception:
            if added_hook and self._key_hook_handle is not None:
                keyboard.unhook(self._key_hook_handle)
                self._key_hook_handle = None
            raise
        game_sec = int(self.elapsed_real * GAME_SPEED)
        mins, secs = divmod(game_sec, 60)
        status = "RUN" if self.running else f"PAUSE({self.hotkeys['hud_timer'].upper()})"
        self.lbl_time.config(text=f"{mins:02d}:{secs:02d} [{status}]")

    def stop_listeners(self):
        self.suspend_input_tracking()

    def save_hud_position(self):
        position = [self.win.winfo_x(), self.win.winfo_y()]
        try:
            config = load_hotkey_config()
            config["hud_pos"] = position
            save_hotkey_config(config)
            self.hotkeys = config
        except (OSError, ValueError) as error:
            logging.exception("Could not save HUD position")
            messagebox.showerror(
                "Không lưu được vị trí HUD", str(error), parent=self.win
            )

    def close(self):
        if self.win.winfo_exists():
            self.save_hud_position()
            self.stop_listeners()
            self.win.destroy()

    def toggle_compact(self):
        self.win.after(0, self._toggle_compact_ui)

    def _toggle_compact_ui(self):
        self.compact_mode = not self.compact_mode
        if self.compact_mode:
            self.detail_frame.pack_forget()
        else:
            self.detail_frame.pack(fill="x")

    def toggle_lock(self):
        self.win.after(0, self._toggle_lock_ui)

    def _toggle_lock_ui(self):
        self.locked = not self.locked
        self.set_click_through(self.locked)
        self.lbl_lock.config(text="🔒" if self.locked else "✋ KÉO", fg="#90a4ae" if self.locked else "#00e5ff")
        if self.locked:
            self.save_hud_position()

    def toggle_timer(self):
        self.win.after(0, self._toggle_timer_ui)

    def _toggle_timer_ui(self):
        self.running = not self.running
        if self.running:
            now = time.time()
            self.last_tick = now
            self.last_tc_press = now
            self.live_feedback = (
                f"Đang theo dõi phím: Bấm {self.hotkeys['economy_prefix'].upper()}->"
                f"{self.hotkeys['economy_house'].upper()} xây ngay 2 Nhà E đầu trận!"
            )
            winsound.Beep(880, 100)
        else:
            winsound.Beep(440, 100)

    def cycle_tip(self):
        self.win.after(0, self._cycle_tip_ui)

    def _cycle_tip_ui(self):
        self.tip_idx = (self.tip_idx + 1) % len(DEFENSE_SCENARIOS)

    def reset_timer(self):
        self.win.after(0, self._reset_timer_ui)

    def _reset_timer_ui(self):
        self.running = False
        self.elapsed_real = 0.0
        self.last_step_idx = -1
        self.last_civ_idx = -1
        self.last_key = ""
        self.last_key_time = 0.0
        self.houses_built = 0
        self.farms_built = 0
        self.has_lumber = False
        self.has_mill = False
        self.docks_built = 0
        self.forest_walls_built = 0
        self.first_military_time = None
        self.has_blacksmith = False
        self.last_tc_press = time.time()
        self.last_tc_warn = 0.0
        self.held_modifiers.clear()
        self.action_timestamps.clear()
        self.live_feedback = (
            f"Đã Reset — Bấm {self.hotkeys['hud_timer'].upper()} khi vào trận mới."
        )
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
        status = "RUN" if self.running else f"PAUSE({self.hotkeys['hud_timer'].upper()})"
        self.lbl_time.config(text=f"{mins:02d}:{secs:02d} [{status}]", fg="#00e676" if self.running else "#ff5252")

        # Cảnh báo quên bấm TC hoặc nâng cấp Lò rèn.
        tc_idle_sec = now - self.last_tc_press
        alerts = []
        if self._should_warn_blacksmith():
            alerts.append(
                f"⚠ Đã có nhà quân 90s: Bấm {self.hotkeys['select_blacksmith'].upper()} nâng Giáp/Công!"
            )
        if self.running and game_sec < 1800 and tc_idle_sec > 28:
            alerts.append(
                f"⚠ {int(tc_idle_sec)}s chưa bấm TC! "
                f"Bấm {self._tc_train_reminder()} ngay"
            )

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
        steps = self._strategy_steps()
        curr_idx = 0
        for i, (t, _, _) in enumerate(steps):
            if game_sec >= t:
                curr_idx = i
            else:
                break

        if self.running and curr_idx != self.last_step_idx:
            self.last_step_idx = curr_idx
            winsound.Beep(1000, 80)
            self.voice.speak(self._render_hotkeys(steps[curr_idx][2]))

        self.lbl_current.config(text=f"▶ {self._render_hotkeys(steps[curr_idx][1])}")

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
                self.voice.speak(self._render_hotkeys(civ_alerts[civ_idx][2]))
            self.lbl_civ.config(
                text=f"★ CÔNG NGHỆ VĂN MINH: {self._render_hotkeys(civ_alerts[civ_idx][1])}"
            )
        else:
            self.lbl_civ.config(text=f"★ {CIV_PROFILES[self.civ_name]['passive']}")

        if not self.compact_mode:
            self.lbl_tip.config(
                text=self._render_hotkeys(DEFENSE_SCENARIOS[self.tip_idx])
            )

        self.win.after(250, self._update_loop)


class HotkeyDialog:
    def __init__(self, master, hotkeys, on_save, on_close):
        self.window = tk.Toplevel(master)
        self.window.title("Cài đặt phím tắt")
        self.window.geometry("660x570")
        self.window.resizable(False, False)
        self.window.transient(master)
        self.window.attributes("-topmost", True)

        self.hotkeys = copy.deepcopy(hotkeys)
        self.on_save = on_save
        self.on_close = on_close
        self.closed = False

        tk.Label(
            self.window,
            text="Chọn một mục rồi bấm Gán lại. Nhấn Esc để hủy thao tác ghi phím.",
            font=("Segoe UI", 9), anchor="w", padx=12, pady=10
        ).pack(fill="x")

        table_frame = tk.Frame(self.window, padx=12)
        table_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            table_frame,
            columns=("group", "action", "binding"),
            show="headings",
            selectmode="browse",
            height=18,
        )
        self.tree.heading("group", text="Nhóm")
        self.tree.heading("action", text="Thao tác")
        self.tree.heading("binding", text="Phím hiện tại")
        self.tree.column("group", width=155, stretch=False)
        self.tree.column("action", width=340, stretch=True)
        self.tree.column("binding", width=130, stretch=False)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for group, fields in HOTKEY_FIELD_GROUPS:
            for key, label in fields:
                self.tree.insert(
                    "", "end", iid=key,
                    values=(group, label, self.hotkeys[key].upper())
                )
        self.tree.selection_set(next(iter(DEFAULT_HOTKEYS)))

        self.status = tk.StringVar(value="Phím chuỗi xây dựng chỉ nhận một phím đơn.")
        tk.Label(
            self.window, textvariable=self.status, font=("Segoe UI", 8),
            fg="#607d8b", anchor="w", padx=12, pady=6
        ).pack(fill="x")

        buttons = tk.Frame(self.window, padx=12, pady=8)
        buttons.pack(fill="x")
        tk.Button(
            buttons, text="Gán lại phím", command=self.capture_selected
        ).pack(side="left")
        tk.Button(
            buttons, text="Lưu cấu hình", command=self.save
        ).pack(side="right", padx=(6, 0))
        tk.Button(
            buttons, text="Hủy", command=self.close
        ).pack(side="right")

        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.grab_set()
        self.window.lift()

    def capture_selected(self):
        selection = self.tree.selection()
        if not selection:
            self.status.set("Hãy chọn một thao tác cần gán phím.")
            return

        key = selection[0]
        if key in SEQUENCE_HOTKEYS:
            self.status.set("Nhấn một phím đơn; nhấn Esc để hủy.")
        else:
            self.status.set("Nhấn tổ hợp phím; nhấn Esc để hủy.")
        self.window.update_idletasks()

        try:
            binding = keyboard.read_hotkey(suppress=False)
        except (OSError, ValueError) as error:
            messagebox.showerror("Không đọc được phím", str(error), parent=self.window)
            self.status.set("Không thể ghi phím. Hãy thử lại.")
            return

        binding = binding.strip().lower()
        if binding in ("esc", "escape"):
            self.status.set("Đã hủy thao tác ghi phím.")
            return
        try:
            binding = _validate_hotkey_binding(key, binding)
        except ValueError as error:
            messagebox.showerror("Phím không hợp lệ", str(error), parent=self.window)
            self.status.set("Phím chưa được thay đổi.")
            return

        self.hotkeys[key] = binding
        self.tree.set(key, "binding", binding.upper())
        self.status.set(f"Đã gán {binding.upper()}. Lưu cấu hình để áp dụng.")

    def save(self):
        try:
            self.hotkeys = validate_hotkey_config(self.hotkeys)
            save_hotkey_config(self.hotkeys)
        except (OSError, ValueError) as error:
            messagebox.showerror("Không lưu được cấu hình", str(error), parent=self.window)
            return

        self.on_save(copy.deepcopy(self.hotkeys))
        messagebox.showinfo(
            "Đã lưu", "Cấu hình phím tắt đã được lưu vào config.json.",
            parent=self.window
        )
        self.close()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.window.grab_release()
        self.window.destroy()
        self.on_close()


class LauncherApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AoE2:DE Tactical Companion v1.5")
        self.root.geometry("520x860")
        self.root.configure(bg="#181b20")
        self.root.resizable(False, False)

        try:
            self.hotkeys = load_hotkey_config()
        except (OSError, ValueError) as error:
            messagebox.showerror("Lỗi config.json", str(error), parent=self.root)
            self.root.destroy()
            raise

        self.voice = VoiceEngine(
            self.hotkeys["voice_name"], self.hotkeys["voice_rate"]
        )
        self.hud = None
        self.hotkey_dialog = None
        self.closing = False
        self._voice_discovery_applied = False
        self._voice_save_after = None
        self._build_launcher()
        self.root.after(100, self._poll_voice_discovery)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_launcher(self):
        tk.Label(self.root, text="AOE2:DE TACTICAL COMPANION v1.5", font=("Segoe UI", 12, "bold"), fg="#ffd54f", bg="#181b20").pack(pady=(15, 4))
        tk.Label(self.root, text="Lý thuyết chuẩn • Theo dõi phím thực tế • Công nghệ Văn minh", font=("Segoe UI", 8), fg="#90a4ae", bg="#181b20").pack(pady=(0, 14))

        frame = tk.Frame(self.root, bg="#181b20", padx=25)
        frame.pack(fill="x")

        tk.Label(frame, text="1. Chọn Bản đồ:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_map = ttk.Combobox(frame, values=list(MAP_STRATEGIES.keys()), state="readonly")
        self.cb_map.current(0)
        self.cb_map.pack(fill="x", pady=(3, 10))

        tk.Label(frame, text="2. Chọn Vị trí thi đấu:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_pos = ttk.Combobox(frame, values=list(STRATEGIES.keys()), state="readonly")
        self.cb_pos.current(0)
        self.cb_pos.pack(fill="x", pady=(3, 10))

        tk.Label(frame, text="3. Chọn Văn minh của bạn:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_civ = ttk.Combobox(frame, values=list(CIV_PROFILES.keys()), state="readonly")
        self.cb_civ.current(0)
        self.cb_civ.pack(fill="x", pady=(3, 10))

        tk.Label(frame, text="4. Quân địch cùng cánh:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_enemy = ttk.Combobox(
            frame, values=list(ENEMY_COUNTERS.keys()), state="readonly"
        )
        self.cb_enemy.set("Không xác định")
        self.cb_enemy.pack(fill="x", pady=(3, 8))

        tk.Label(frame, text="5. Chọn Giọng đọc:", font=("Segoe UI", 9, "bold"), fg="#ffffff", bg="#181b20", anchor="w").pack(fill="x")
        self.cb_voice = ttk.Combobox(frame, values=(), state="readonly")
        self.cb_voice.pack(fill="x", pady=(3, 5))

        voice_controls = tk.Frame(frame, bg="#181b20")
        voice_controls.pack(fill="x", pady=(0, 3))
        self.voice_rate_var = tk.IntVar(value=self.hotkeys["voice_rate"])
        self.voice_rate_scale = tk.Scale(
            voice_controls, from_=140, to=220, resolution=1,
            orient="horizontal", variable=self.voice_rate_var,
            command=self._on_voice_rate_changed, showvalue=True,
            label="Tốc độ đọc", font=("Segoe UI", 8), fg="#ffffff",
            bg="#181b20", highlightthickness=0, length=280,
        )
        self.voice_rate_scale.pack(side="left", fill="x", expand=True)
        self.btn_voice_test = tk.Button(
            voice_controls, text="🔊 Nghe thử", command=self._preview_voice,
            font=("Segoe UI", 8, "bold"), fg="#ffffff", bg="#37474f",
            activebackground="#455a64", relief="flat", padx=8,
            cursor="hand2", state="disabled"
        )
        self.btn_voice_test.pack(side="right", padx=(8, 0), pady=(16, 0))
        self.voice_status_var = tk.StringVar(
            value="Đang quét giọng đọc SAPI5 và Windows OneCore..."
        )
        tk.Label(
            frame, textvariable=self.voice_status_var,
            font=("Segoe UI", 8), fg="#90a4ae", bg="#181b20",
            anchor="w", wraplength=460, justify="left"
        ).pack(fill="x", pady=(0, 5))

        self.var_voice = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame, text="Bật Trợ lý Giọng nói nhắc việc & công nghệ văn minh", variable=self.var_voice,
            font=("Segoe UI", 9), fg="#81c784", bg="#181b20", selectcolor="#263238",
            activebackground="#181b20", activeforeground="#81c784",
            command=lambda: setattr(self.voice, "enabled", self.var_voice.get())
        ).pack(anchor="w", pady=(0, 8))

        preview_frame = tk.LabelFrame(
            self.root, text="Xem trước giáo án (mm:ss - nội dung)",
            font=("Segoe UI", 9, "bold"), fg="#ffd54f", bg="#181b20",
            padx=6, pady=6
        )
        preview_frame.pack(fill="both", expand=True, padx=25, pady=(0, 8))
        self.preview_text = tk.Text(
            preview_frame, height=12, wrap="word", state="disabled",
            font=("Segoe UI", 8), bg="#121417", fg="#eceff1",
            insertbackground="#ffffff", relief="flat"
        )
        preview_scrollbar = ttk.Scrollbar(
            preview_frame, orient="vertical", command=self.preview_text.yview
        )
        self.preview_text.configure(yscrollcommand=preview_scrollbar.set)
        self.preview_text.pack(side="left", fill="both", expand=True)
        preview_scrollbar.pack(side="right", fill="y")
        for combobox in (self.cb_map, self.cb_pos, self.cb_civ, self.cb_enemy):
            combobox.bind("<<ComboboxSelected>>", self._on_selection_changed)
        self.cb_voice.bind("<<ComboboxSelected>>", self._on_voice_selected)
        self._refresh_plan_preview()

        btn_hotkeys = tk.Button(
            self.root, text="⚙ Cài đặt phím tắt", font=("Segoe UI", 9, "bold"),
            fg="#ffffff", bg="#37474f", activebackground="#455a64",
            relief="flat", pady=6, cursor="hand2",
            command=self.open_hotkey_dialog
        )
        btn_hotkeys.pack(fill="x", padx=25, pady=(0, 8))

        btn_launch = tk.Button(
            self.root, text="▶ KHỞI CHẠY HUD OVERLAY", font=("Segoe UI", 10, "bold"),
            fg="#121417", bg="#00e676", activebackground="#00c853", relief="flat", pady=8, cursor="hand2",
            command=self.launch_hud
        )
        btn_launch.pack(fill="x", padx=25)

    def _on_selection_changed(self, event):
        self._refresh_plan_preview()
        if (
            event.widget is self.cb_enemy
            and self.hud
            and self.hud.win.winfo_exists()
        ):
            self.hud.set_enemy_civ(self.cb_enemy.get())

    def _refresh_plan_preview(self):
        steps = build_plan_preview(
            self.cb_map.get(), self.cb_pos.get(), self.cb_civ.get()
        )
        text = "\n".join(
            f"{game_sec // 60:02d}:{game_sec % 60:02d} - {description}"
            for game_sec, description in steps
        )
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", text)
        self.preview_text.configure(state="disabled")

    def _poll_voice_discovery(self):
        if self._voice_discovery_applied or not self.root.winfo_exists():
            return
        if not self.voice.voices_ready:
            self.root.after(100, self._poll_voice_discovery)
            return

        voices = self.voice.get_voice_options()
        labels = [voice["label"] for voice in voices]
        self.cb_voice.configure(values=labels)
        selected = self.voice.selected_voice_name
        if selected:
            self.cb_voice.set(selected)
        self.btn_voice_test.configure(
            state="normal" if voices else "disabled"
        )
        if voices:
            status = f"Đã tìm thấy {len(voices)} giọng đọc ngoại tuyến."
            if not self.voice.has_vietnamese_voice:
                status += " Chưa có giọng Vietnam/vi-VN/An; đang dùng giọng mặc định."
        else:
            status = "Không tìm thấy giọng đọc ngoại tuyến khả dụng."
        if self.voice.discovery_error:
            status += f" {self.voice.discovery_error}"
        self.voice_status_var.set(status)
        self._voice_discovery_applied = True

    def _on_voice_selected(self, event):
        if event.widget is not self.cb_voice:
            return
        try:
            self.voice.set_voice(self.cb_voice.get())
            self._persist_voice_preferences(self.voice.selected_voice_name)
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Không thể chọn giọng đọc", str(error), parent=self.root
            )

    def _on_voice_rate_changed(self, value):
        rate = int(float(value))
        self.voice.set_rate(rate)
        if self._voice_save_after is not None:
            self.root.after_cancel(self._voice_save_after)
        self._voice_save_after = self.root.after(
            400, self._persist_voice_preferences
        )

    def _persist_voice_preferences(self, voice_name=None):
        self._voice_save_after = None
        try:
            config = load_hotkey_config()
            if voice_name is not None:
                config["voice_name"] = voice_name
            config["voice_rate"] = self.voice.voice_rate
            save_hotkey_config(config)
            self.hotkeys = config
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Không lưu được giọng đọc", str(error), parent=self.root
            )

    def _preview_voice(self):
        if not self.voice.voices_ready:
            self.voice_status_var.set("Đang quét các giọng đọc...")
            return
        if not self.voice.selected_voice_name:
            messagebox.showwarning(
                "Không có giọng đọc",
                "Không tìm thấy giọng đọc ngoại tuyến trên máy này.",
                parent=self.root,
            )
            return
        self.voice.speak(
            "Chào bạn, trợ lý chiến thuật AoE2 đã sẵn sàng!",
            force=True,
        )

    def open_hotkey_dialog(self):
        if self.hotkey_dialog and self.hotkey_dialog.window.winfo_exists():
            self.hotkey_dialog.window.lift()
            return
        try:
            self.hotkeys = load_hotkey_config()
        except (OSError, ValueError) as error:
            messagebox.showerror("Lỗi config.json", str(error), parent=self.root)
            return
        if self.hud and self.hud.win.winfo_exists():
            self.hud.suspend_input_tracking()
        self.hotkey_dialog = HotkeyDialog(
            self.root, self.hotkeys, self._save_hotkeys, self._hotkey_dialog_closed
        )

    def _save_hotkeys(self, hotkeys):
        self.hotkeys = validate_hotkey_config(hotkeys)

    def _hotkey_dialog_closed(self):
        self.hotkey_dialog = None
        if not self.closing and self.hud and self.hud.win.winfo_exists():
            try:
                self.hud.resume_input_tracking(self.hotkeys)
            except (OSError, ValueError) as error:
                messagebox.showerror(
                    "Không đăng ký được phím tắt", str(error), parent=self.root
                )

    def launch_hud(self):
        if self.hud and self.hud.win.winfo_exists():
            self.hud.close()
        self.hud = None
        try:
            self.hud = TacticalOverlay(
                self.root, self.cb_pos.get(), self.cb_civ.get(), self.voice,
                self.cb_map.get(), self.cb_enemy.get()
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("Lỗi config.json", str(error), parent=self.root)

    def run(self):
        self.root.mainloop()

    def close(self):
        self.closing = True
        if self._voice_save_after is not None:
            self.root.after_cancel(self._voice_save_after)
            self._voice_save_after = None
            self._persist_voice_preferences()
        if self.hud and self.hud.win.winfo_exists():
            self.hud.close()
        if self.hotkey_dialog and self.hotkey_dialog.window.winfo_exists():
            self.hotkey_dialog.close()
        self.voice.close()
        self.root.destroy()


if __name__ == "__main__":
    LauncherApp().run()