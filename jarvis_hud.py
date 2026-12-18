import tkinter as tk
from tkinter import scrolledtext, simpledialog
import json, os, math, time, random, subprocess, psutil

STATE_FILE = "/tmp/jarvis_state.json"
CMD_FILE = "/tmp/jarvis_cmd.txt"
MUTE_FLAG_FILE = "/tmp/jarvis_muted.flag"
MEM_FILE = os.path.expanduser("~/jarvis_memory.json")
PROTO_FILE = os.path.expanduser("~/jarvis_protocols.json")
SCHED_FILE = os.path.expanduser("~/jarvis_schedule.json")
WORKSHOP_DIR = os.path.expanduser("~/jarvis_files")

THEMES = [
    {"name": "MARK LXXXV GOLD", "bg": "#0f0505", "panel": "#1a0909", "card": "#290e0e", "hover": "#451616", "border": "#7f1d1d", "grid": "#220c0c", "accent": "#fbbf24", "accent2": "#f87171", "glow": "#451a03", "text": "#fef3c7", "muted": "#a8a29e"},
    {"name": "MARK VI CYAN", "bg": "#030711", "panel": "#070f1f", "card": "#0b1830", "hover": "#13294f", "border": "#164e63", "grid": "#09192f", "accent": "#00f0ff", "accent2": "#38bdf8", "glow": "#083344", "text": "#f1f5f9", "muted": "#64748b"},
    {"name": "MARK XLIII STEALTH", "bg": "#040615", "panel": "#090d26", "card": "#10173d", "hover": "#1b2663", "border": "#312e81", "grid": "#0d1233", "accent": "#818cf8", "accent2": "#c084fc", "glow": "#1e1b4b", "text": "#eef2ff", "muted": "#6366f1"},
]

STATUS_MAP = {
    "STANDBY": (None, "ONLINE // AWAITING 'JARVIS'"),
    "LISTENING": ("#00ff88", "LISTENING // VOICE CAPTURE"),
    "PROCESSING": ("#fbbf24", "PROCESSING // NEURAL CORE"),
    "VOCALIZING": ("#38bdf8", "VOCALIZING // SYNTHESIS"),
    "MUTED": ("#c084fc", "MIC MUTED // TEXT ONLY"),
    "OFFLINE": ("#ef4444", "SYSTEM OFFLINE"),
}

PERSONAS = [("UK RYAN", "switch voice to british"), ("US GUY", "switch voice to american"), ("IN MADHUR", "switch voice to hindi")]

import math

def _shade_hex(base_hex, factor):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor)))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor)))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor)))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor)))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor)))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor)))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor, spec=0.0):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    add = int(spec * 95)
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor) + add))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor) + add))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor) + int(add * 0.7)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor, spec=0.0):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    add = int(spec * 95)
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor) + add))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor) + add))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor) + int(add * 0.7)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor, spec=0.0):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    add = int(spec * 95)
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor) + add))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor) + add))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor) + int(add * 0.7)))
    return f"#{r:02x}{g:02x}{b:02x}"

def _shade_hex(base_hex, factor, spec=0.0):
    base_hex = base_hex.lstrip("#")
    if len(base_hex) != 6:
        return "#fbbf24"
    add = int(spec * 95)
    r = max(0, min(255, int(int(base_hex[0:2], 16) * factor) + add))
    g = max(0, min(255, int(int(base_hex[2:4], 16) * factor) + add))
    b = max(0, min(255, int(int(base_hex[4:6], 16) * factor) + int(add * 0.7)))
    return f"#{r:02x}{g:02x}{b:02x}"

def draw_ironman_hologram(cv, cx, cy, angle_deg, th, status, alert_mode, theme_name="MARK LXXXV"):
    try:
        mx = cv.winfo_pointerx() - cv.winfo_rootx() - cx
        my = cv.winfo_pointery() - cv.winfo_rooty() - cy
        yaw_deg = max(-24.0, min(24.0, mx * 0.14)) + math.sin(math.radians(angle_deg * 1.0)) * 4.0
        pitch_deg = max(-13.0, min(13.0, my * 0.09)) + math.cos(math.radians(angle_deg * 0.8)) * 1.8
    except Exception:
        yaw_deg = math.sin(math.radians(angle_deg * 1.0)) * 8.0
        pitch_deg = math.cos(math.radians(angle_deg * 0.8)) * 2.0

    ryaw, rpitch = math.radians(yaw_deg), math.radians(pitch_deg)
    cyaw, syaw = math.cos(ryaw), math.sin(ryaw)
    cpit, spit = math.cos(rpitch), math.sin(rpitch)

    bob = math.sin(math.radians(angle_deg * 1.8)) * 2.2
    talking = (status == "VOCALIZING")
    thinking = (status == "PROCESSING")

    if talking:
        s1 = math.sin(math.radians(angle_deg * 15.0))
        s2 = math.sin(math.radians(angle_deg * 24.0 + 35.0))
        syllable = max(0.0, s1 * 0.55 + s2 * 0.45 + 0.35)
        jaw_drop = 2.0 + min(1.0, syllable) * 9.5
    else:
        syllable = 0.0
        jaw_drop = 0.0

    plate_lift = 0.0
    if alert_mode:
        pulse_cyc = (angle_deg % 360)
        if pulse_cyc < 36:
            plate_lift = math.sin(math.radians(pulse_cyc * 5)) * 7.5

    scale = 1.24 if (talking or thinking or alert_mode) else 1.20

    def xform(x, y, z):
        y1 = y * cpit - z * spit
        z1 = y * spit + z * cpit
        rx = x * cyaw + z1 * syaw
        rz = -x * syaw + z1 * cyaw
        return rx, y1, rz

    def proj(x, y, z):
        rx, y1, rz = xform(x, y, z)
        persp = 300.0 / (300.0 - rz)
        return cx + rx * persp * scale, (cy - 4 + bob) + y1 * persp * scale, rz, (rx, y1, rz)

    t_acc = th.get("accent", "#eab308").lower()
    t_acc2 = th.get("accent2", "#38bdf8").lower()
    t_pan = th.get("panel", "#1f2937").lower()
    if alert_mode:
        crimson, crimson_dark = "#dc2626", "#7f1d1d"
        gold, gold_hi = "#fbbf24", "#fef08a"
        rim_col, eye_core, eye_aura = "#ff4d4d", "#ffffff", "#ff2a2a"
    elif t_acc in ("#eab308", "#f59e0b", "#fbbf24", "#d97706") or "fbbf" in t_acc or "eab3" in t_acc:
        # Classic Mark LXXXV Hot-Rod Red & Gold
        crimson, crimson_dark = "#b91c1c", "#7f1d1d"
        gold, gold_hi = "#eab308", "#fef08a"
        rim_col, eye_core, eye_aura = "#38bdf8", "#ffffff", "#7dd3fc"
    elif "38bdf8" in t_acc or "00f" in t_acc or "06b6d4" in t_acc or "22d3ee" in t_acc:
        # Stark Hologram / Cobalt-Cyan Armor
        crimson, crimson_dark = "#1d4ed8", "#1e3a8a"
        gold, gold_hi = "#38bdf8", "#bae6fd"
        rim_col, eye_core, eye_aura = "#7dd3fc", "#ffffff", "#e0f2fe"
    elif "10b981" in t_acc or "22c55e" in t_acc or "4ade80" in t_acc:
        # Stealth / Emerald Tactical Armor
        crimson, crimson_dark = "#1f2937", "#111827"
        gold, gold_hi = "#10b981", "#a7f3d0"
        rim_col, eye_core, eye_aura = "#34d399", "#ffffff", "#6ee7b7"
    elif "a855f7" in t_acc or "c084fc" in t_acc or "8b5cf6" in t_acc:
        # Bleeding-Edge Ultraviolet / Vibranium Armor
        crimson, crimson_dark = "#4c1d95", "#2e1065"
        gold, gold_hi = "#c084fc", "#f3e8ff"
        rim_col, eye_core, eye_aura = "#e879f9", "#ffffff", "#f5d0fe"
    elif "94a3b8" in t_acc or "cbd5e1" in t_acc or "e2e8f0" in t_acc or "ffffff" in t_acc:
        # War Machine / Mark II Brushed Titanium-Silver
        crimson, crimson_dark = "#334155", "#1e293b"
        gold, gold_hi = "#cbd5e1", "#f8fafc"
        rim_col, eye_core, eye_aura = "#ef4444", "#ffffff", "#f87171"
    else:
        # Custom Theme Auto-Adapted Suit
        crimson = _shade_hex(t_pan, 1.8) if t_pan.startswith("#") else "#334155"
        crimson_dark = _shade_hex(crimson, 0.65)
        gold = th.get("accent", "#eab308")
        gold_hi = _shade_hex(gold, 1.25, 0.3)
        rim_col = th.get("accent2", "#38bdf8")
        eye_core, eye_aura = "#ffffff", rim_col

    # 1. Hologram Projector Emitter Base & Orbiting Stark Gyro Rings
    base_y = cy + 78
    for rx_b, ry_b, off in [(66, 10, 0), (44, 6, 4)]:
        cv.create_oval(cx - rx_b, base_y + off - ry_b, cx + rx_b, base_y + off + ry_b,
                       outline=rim_col if off else gold, width=1 if off else 2, dash=(4, 3))
    for r_ring, spd, span in [(74, 1.3, 52), (66, -1.9, 44)]:
        for k in range(3):
            st = (angle_deg * spd + k * 120) % 360
            cv.create_arc(cx - r_ring, cy - 6 - r_ring * 0.78, cx + r_ring, cy - 6 + r_ring * 0.78,
                          start=st, extent=span, style="arc", outline=rim_col, width=1)

    # 2. Screen-Accurate Iron Man Mark LXXXV Helmet Only
    pts = {
        "top_c": (0, -56, 4),
        "top_f": (0, -50, 19),
        "dome_l1": (-21, -49, 12), "dome_r1": (21, -49, 12),
        "dome_l2": (-35, -34, 4),  "dome_r2": (35, -34, 4),
        "side_l":  (-42, -8, 2),   "side_r":  (42, -8, 2),
        "ear_l":   (-43, 14, 4),   "ear_r":   (43, 14, 4),
        "jaw_bk_l":(-34, 40, 4),   "jaw_bk_r":(34, 40, 4),

        # Iconic Mark 85 Gold Forehead & Brow V-Cut
        "fh_c":   (0, -41 - plate_lift * 0.6, 26 + plate_lift * 0.2),
        "fh_l":   (-17, -43 - plate_lift * 0.5, 22),
        "fh_r":   (17, -43 - plate_lift * 0.5, 22),
        "brow_c": (0, -6 - plate_lift, 36 + plate_lift * 0.4),
        "brow_l": (-28, -14 - plate_lift * 0.8, 25),
        "brow_r": (28, -14 - plate_lift * 0.8, 25),
        "temp_l": (-34, -2 - plate_lift * 0.5, 18),
        "temp_r": (34, -2 - plate_lift * 0.5, 18),

        # Sculpted Nasal Bridge & Cheekbones
        "nose_m": (0, 10 - plate_lift * 0.4, 38),
        "nose_b": (0, 23 - plate_lift * 0.2, 39),
        "cheek_il": (-11, 21 - plate_lift * 0.2, 35),
        "cheek_ir": (11, 21 - plate_lift * 0.2, 35),
        "cheek_ol": (-33, 16, 21),
        "cheek_or": (33, 16, 21),
        "cheek_bl": (-27, 32, 24),
        "cheek_br": (27, 32, 24),

        # Upper Lip & Mouth Seam
        "ulip_c": (0, 33, 36),
        "mouth_l": (-15, 35, 32),
        "mouth_r": (15, 35, 32),

        # Articulated Lower Chin-Guard
        "lmouth_l": (-14, 36.5 + jaw_drop * 0.9, 31 - jaw_drop * 0.2),
        "lmouth_r": (14, 36.5 + jaw_drop * 0.9, 31 - jaw_drop * 0.2),
        "llip_c":   (0, 35 + jaw_drop * 0.95, 35 - jaw_drop * 0.2),
        "chin_l":   (-13, 57 + jaw_drop, 29 - jaw_drop * 0.35),
        "chin_r":   (13, 57 + jaw_drop, 29 - jaw_drop * 0.35),
        "chin_c":   (0, 60 + jaw_drop, 32 - jaw_drop * 0.35),
        "mand_l":   (-25, 47 + jaw_drop * 0.7, 17 - jaw_drop * 0.2),
        "mand_r":   (25, 47 + jaw_drop * 0.7, 17 - jaw_drop * 0.2),
    }
    p2 = {k: proj(*v) for k, v in pts.items()}

    lx, ly, lz = -0.32, -0.50, 0.80

    facets = [
        (["top_c", "top_f", "dome_l1"], crimson),
        (["top_c", "dome_r1", "top_f"], crimson),
        (["top_c", "dome_l1", "dome_l2"], crimson),
        (["top_c", "dome_r2", "dome_r1"], crimson),
        (["dome_l1", "fh_l", "brow_l", "dome_l2"], crimson),
        (["dome_r1", "dome_r2", "brow_r", "fh_r"], crimson),
        (["dome_l2", "brow_l", "temp_l", "side_l"], crimson),
        (["dome_r2", "side_r", "temp_r", "brow_r"], crimson),
        (["side_l", "temp_l", "cheek_ol", "ear_l"], crimson),
        (["side_r", "ear_r", "cheek_or", "temp_r"], crimson),
        (["ear_l", "cheek_ol", "cheek_bl", "jaw_bk_l"], crimson_dark),
        (["ear_r", "jaw_bk_r", "cheek_br", "cheek_or"], crimson_dark),
        (["jaw_bk_l", "cheek_bl", "mand_l"], crimson_dark),
        (["jaw_bk_r", "mand_r", "cheek_br"], crimson_dark),

        (["top_f", "fh_c", "fh_l"], gold),
        (["top_f", "fh_r", "fh_c"], gold),
        (["fh_c", "brow_c", "brow_l", "fh_l"], gold),
        (["fh_c", "fh_r", "brow_r", "brow_c"], gold),
        (["brow_c", "nose_m", "cheek_il", "temp_l"], gold),
        (["brow_c", "temp_r", "cheek_ir", "nose_m"], gold),
        (["nose_m", "nose_b", "cheek_il"], gold),
        (["nose_m", "cheek_ir", "nose_b"], gold),
        (["temp_l", "cheek_il", "cheek_bl", "cheek_ol"], gold),
        (["temp_r", "cheek_or", "cheek_br", "cheek_ir"], gold),
        (["cheek_il", "nose_b", "ulip_c", "mouth_l", "cheek_bl"], gold),
        (["cheek_ir", "cheek_br", "mouth_r", "ulip_c", "nose_b"], gold),
        (["lmouth_l", "llip_c", "chin_c", "chin_l"], gold),
        (["llip_c", "lmouth_r", "chin_r", "chin_c"], gold),
        (["mand_l", "lmouth_l", "chin_l"], gold),
        (["mand_r", "chin_r", "lmouth_r"], gold),
    ]

    rendered = []
    for keys, base_col in facets:
        v0, v1, v2 = p2[keys[0]][3], p2[keys[1]][3], p2[keys[2]][3]
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        nlen = math.hypot(nx, ny, nz) or 1.0
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
        if nz < 0:
            nx, ny, nz = -nx, -ny, -nz
        dot = nx * lx + ny * ly + nz * lz
        diff = max(0.38, min(1.42, 0.48 + 0.90 * dot))
        spec = max(0.0, (dot - 0.66) * 2.3)
        avg_z = sum(p2[k][2] for k in keys) / len(keys)
        rendered.append((avg_z, keys, _shade_hex(base_col, diff, spec)))

    rendered.sort(key=lambda item: item[0])
    for _, keys, fill_c in rendered:
        coords = [c for k in keys for c in p2[k][:2]]
        cv.create_polygon(coords, fill=fill_c, outline=fill_c, width=1)

    # 3. Glowing Mouth Cavity & Vocalizer when J.A.R.V.I.S. talks
    if jaw_drop > 1.0:
        mouth_cavity = [p2["mouth_l"][:2], p2["ulip_c"][:2], p2["mouth_r"][:2],
                        p2["lmouth_r"][:2], p2["llip_c"][:2], p2["lmouth_l"][:2]]
        cv.create_polygon([c for pt in mouth_cavity for c in pt], fill="#030712", outline="#1e293b", width=1)
        yl = (p2["ulip_c"][1] + p2["llip_c"][1]) * 0.5
        xl1 = (p2["mouth_l"][0] + p2["lmouth_l"][0]) * 0.5 + 3
        xl2 = (p2["mouth_r"][0] + p2["lmouth_r"][0]) * 0.5 - 3
        if xl2 > xl1:
            cv.create_line(xl1, yl, xl2, yl, fill=eye_aura, width=3)
            cv.create_line(xl1 + 3, yl, xl2 - 3, yl, fill="#ffffff", width=1)

    # 4. Authentic Iron Man Armor Panel Seams & Specular Highlights
    seams = [
        ("top_f", "fh_l", "#451a03", 2), ("top_f", "fh_r", "#451a03", 2),
        ("fh_l", "brow_l", "#451a03", 2), ("fh_r", "brow_r", "#451a03", 2),
        ("brow_l", "temp_l", "#451a03", 2), ("brow_r", "temp_r", "#451a03", 2),
        ("temp_l", "cheek_ol", "#451a03", 2), ("temp_r", "cheek_or", "#451a03", 2),
        ("cheek_ol", "cheek_bl", "#451a03", 2), ("cheek_or", "cheek_br", "#451a03", 2),
        ("cheek_bl", "mand_l", "#451a03", 2), ("cheek_br", "mand_r", "#451a03", 2),
        ("mand_l", "chin_l", "#451a03", 2), ("mand_r", "chin_r", "#451a03", 2),
        ("chin_l", "chin_c", "#451a03", 2), ("chin_c", "chin_r", "#451a03", 2),
        ("cheek_bl", "mouth_l", "#451a03", 2), ("mouth_l", "ulip_c", "#451a03", 2),
        ("ulip_c", "mouth_r", "#451a03", 2), ("mouth_r", "cheek_br", "#451a03", 2),
        ("lmouth_l", "llip_c", "#451a03", 2), ("llip_c", "lmouth_r", "#451a03", 2),
        ("fh_c", "brow_c", gold_hi, 1),
        ("brow_c", "brow_l", gold_hi, 1), ("brow_c", "brow_r", gold_hi, 1),
    ]
    for a, b, col, w in seams:
        cv.create_line(p2[a][0], p2[a][1], p2[b][0], p2[b][1], fill=col, width=w)

    # Circular Stark Ear-Cup Servo Pods
    for side_ear in ("ear_l", "ear_r"):
        ex, ey, ez, _ = p2[side_ear]
        if ez > -12:
            cv.create_oval(ex - 6, ey - 8, ex + 6, ey + 8, fill="#9ca3af", outline="#374151", width=1)
            cv.create_oval(ex - 2.5, ey - 3.5, ex + 2.5, ey + 3.5, fill=eye_aura if (talking or alert_mode) else "#1f2937", outline="")

    # 5. Screen-Accurate Sharp Glowing Mark LXXXV Eyes
    for side in (-1, 1):
        sock = [
            proj(side * 29, -5.5 - plate_lift * 0.6, 23)[:2],
            proj(side * 6.5, -0.5 - plate_lift * 0.6, 34)[:2],
            proj(side * 8.5, 6.5 - plate_lift * 0.6, 33)[:2],
            proj(side * 27, 3.5 - plate_lift * 0.6, 23)[:2],
        ]
        lens = [
            proj(side * 27, -4.0 - plate_lift * 0.6, 25)[:2],
            proj(side * 8.0, 0.2 - plate_lift * 0.6, 34.5)[:2],
            proj(side * 9.5, 5.5 - plate_lift * 0.6, 33.5)[:2],
            proj(side * 25.5, 2.8 - plate_lift * 0.6, 25)[:2],
        ]
        core = [
            proj(side * 23, -2.5 - plate_lift * 0.6, 26.5)[:2],
            proj(side * 10.0, 0.7 - plate_lift * 0.6, 34.8)[:2],
            proj(side * 11.0, 4.2 - plate_lift * 0.6, 34.0)[:2],
            proj(side * 22.0, 2.0 - plate_lift * 0.6, 26.5)[:2],
        ]
        cv.create_polygon([c for pt in sock for c in pt], fill="#090d16", outline="")
        cv.create_polygon([c for pt in lens for c in pt], fill=eye_aura, outline="")
        cv.create_polygon([c for pt in core for c in pt], fill=eye_core, outline="")

    # 6. Stark Telemetry Callout
    mark_lbl = "COMBAT OVERDRIVE" if alert_mode else (th.get("name") or theme_name or "MARK LXXXV").upper().replace(" GOLD", "").replace(" CYAN", "").replace(" EMERALD", "").replace(" SILVER", "")
    w_half = max(36, len(mark_lbl) * 3 + 10)
    cv.create_rectangle(cx - w_half, cy - 91, cx + w_half, cy - 76, fill="#050811", outline=rim_col, width=1)
    cv.create_text(cx, cy - 83, text=mark_lbl, anchor="center", fill=gold, font=("Consolas", 7, "bold"))












class JarvisHUD:
    def __init__(self, root):
        self.root = root
        self.root.title("J.A.R.V.I.S. // MARK LXXXV")
        self.root.geometry("740x570")
        self.root.resizable(False, False)
        self.theme_idx = self.persona_idx = 0
        self.angle = self.cpu_val = self.ram_val = 0.0
        self.status, self.mic_level = "STANDBY", 0
        self.last_user = self.last_jarvis = ""
        self.cmd_history, self.hist_idx, self.eq_bars = [], -1, [3.0] * 24
        self._build_ui()
        self.apply_theme()
        self.animate_visuals()
        self.poll_state()

    @property
    def t(self): return THEMES[self.theme_idx]

    def _build_ui(self):
        self.hdr = tk.Frame(self.root, height=40)
        self.hdr.pack(fill="x")
        self.title_lbl = tk.Label(self.hdr, text="⬡ J.A.R.V.I.S. // EESA", font=("Consolas", 11, "bold"))
        self.title_lbl.pack(side="left", padx=14, pady=8)
        self.clock_lbl = tk.Label(self.hdr, text="", font=("Consolas", 10, "bold"))
        self.clock_lbl.pack(side="right", padx=14)
        self.theme_btn = tk.Button(self.hdr, text="◈ MARK VI CYAN", font=("Consolas", 8, "bold"), relief="flat", bd=0, padx=10, pady=3, cursor="hand2", command=self.cycle_theme)
        self.theme_btn.pack(side="right", padx=4)
        self.pinned = False
        self.pin_btn = tk.Button(self.hdr, text="📌 PIN", font=("Consolas", 8, "bold"), relief="flat", bd=0, padx=8, pady=3, cursor="hand2", command=self.toggle_pin)
        self.pin_btn.pack(side="right", padx=4)
        self.alert_mode = False
        self.alert_btn = tk.Button(self.hdr, text="⚠ ALERT", font=("Consolas", 8, "bold"), relief="flat", bd=0, padx=8, pady=3, cursor="hand2", command=self.toggle_alert)
        self.alert_btn.pack(side="right", padx=4)

        self.body = tk.Frame(self.root)
        self.body.pack(fill="both", expand=True, padx=12, pady=10)
        self.left_border = tk.Frame(self.body, padx=1, pady=1)
        self.left_border.pack(side="left", fill="y", padx=(0, 10))
        self.left_col = tk.Frame(self.left_border, width=268)
        self.left_col.pack(fill="both", expand=True)
        self.left_col.pack_propagate(False)

        self.canvas = tk.Canvas(self.left_col, width=264, height=235, highlightthickness=0, cursor="hand2")
        self.canvas.pack(pady=(4, 0))
        self.canvas.bind("<Button-1>", lambda e: self.toggle_mute())
        self.canvas.bind("<Button-3>", lambda e: self.cycle_persona())

        self.status_lbl = tk.Label(self.left_col, text="ONLINE // AWAITING 'JARVIS'", font=("Consolas", 9, "bold"))
        self.status_lbl.pack()
        self.hint_lbl = tk.Label(self.left_col, text="[L-Click: Mic | R-Click: Voice]", font=("Consolas", 7))
        self.hint_lbl.pack(pady=(0, 2))
        self.sys_bar = tk.Label(self.left_col, text="DISK: --% | UP: 0m", font=("Consolas", 7, "bold"))
        self.sys_bar.pack(pady=(0, 2))

        self.eq_canvas = tk.Canvas(self.left_col, width=244, height=32, highlightthickness=0)
        self.eq_canvas.pack(pady=(0, 4))
        self.gauge_canvas = tk.Canvas(self.left_col, width=248, height=72, highlightthickness=0, cursor="hand2")
        self.gauge_canvas.pack(pady=(2, 6))
        self.gauge_canvas.bind("<Button-1>", lambda e: self.open_process_monitor())

        self.ctrl_frame = tk.Frame(self.left_col)
        self.ctrl_frame.pack(fill="x", padx=10, pady=(0, 8))
        self.mute_btn = tk.Button(self.ctrl_frame, text="◉ MUTE MICROPHONE", font=("Consolas", 8, "bold"), relief="flat", bd=0, pady=6, cursor="hand2", command=self.toggle_mute)
        self.mute_btn.pack(fill="x", pady=(0, 4))
        row2 = tk.Frame(self.ctrl_frame)
        row2.pack(fill="x")
        self.persona_btn = tk.Button(row2, text="♪ UK RYAN", font=("Consolas", 8, "bold"), relief="flat", bd=0, pady=6, cursor="hand2", command=self.cycle_persona)
        self.persona_btn.pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.power_btn = tk.Button(row2, text="⏻ POWER OFF", font=("Consolas", 8, "bold"), relief="flat", bd=0, pady=6, cursor="hand2", command=self.power_down)
        self.power_btn.pack(side="left", fill="x", expand=True, padx=(2, 0))

        self.right_col = tk.Frame(self.body)
        self.right_col.pack(side="left", fill="both", expand=True)
        self.log_border = tk.Frame(self.right_col, padx=1, pady=1)
        self.log_border.pack(fill="both", expand=True, pady=(0, 7))
        self.log = scrolledtext.ScrolledText(self.log_border, font=("Consolas", 9), relief="flat", wrap="word", height=9, padx=8, pady=4)
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")

        self.pills_frame = tk.Frame(self.right_col)
        self.pills_frame.pack(fill="x", pady=(0, 7))
        self.pill_btns = []
        for label, cmd in [("☀ WEATHER", "what is the weather right now"), ("⚡ STATUS", "system status report"), ("✦ JOKE", "tell me a clever joke"), ("⏹ STOP", "__STOP__"), ("⌫ CLEAR", "__CLEAR__")]:
            b = tk.Button(self.pills_frame, text=label, font=("Consolas", 7, "bold"), relief="flat", bd=0, padx=5, pady=5, cursor="hand2", command=lambda c=cmd: self.run_pill(c))
            b.pack(side="left", fill="x", expand=True, padx=2)
            self.pill_btns.append(b)

        self.inp_frame = tk.Frame(self.right_col)
        self.inp_frame.pack(fill="x", pady=(0, 7))
        self.entry = tk.Entry(self.inp_frame, font=("Consolas", 10), relief="flat", highlightthickness=1)
        self.entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 5))
        self.entry.bind("<Return>", lambda e: self.send_input())
        self.entry.bind("<Up>", self.history_up)
        self.entry.bind("<Down>", self.history_down)
        self.send_btn = tk.Button(self.inp_frame, text="EXECUTE ➤", font=("Consolas", 9, "bold"), relief="flat", bd=0, padx=12, pady=6, cursor="hand2", command=self.send_input)
        self.send_btn.pack(side="left", padx=(0, 4))
        self.copy_btn = tk.Button(self.inp_frame, text="COPY", font=("Consolas", 9, "bold"), relief="flat", bd=0, padx=9, pady=6, cursor="hand2", command=self.copy_last_reply)
        self.copy_btn.pack(side="left")

        self.grid_frame = tk.Frame(self.right_col)
        self.grid_frame.pack(fill="x")
        self.grid_btns = []
        mods = [("◈ BRIEFING", lambda: self.send_command("give me my daily briefing")), ("◈ DIAGNOSTICS", lambda: self.send_command("run full system diagnostics")), ("◈ SCAN SCREEN", lambda: self.send_command("scan my screen")), ("◈ CLIPBOARD", lambda: self.send_command("analyze my clipboard")), ("❖ PROTOCOLS", self.open_protocols), ("❖ MEMORIES", self.open_memories), ("❖ MISSIONS", self.open_missions), ("❖ WORKSHOP", self.open_workshop)]
        for idx, (label, fn) in enumerate(mods):
            r, c = divmod(idx, 4)
        mods = [("◈ BRIEFING", lambda: self.send_command("give me my daily briefing")), ("◈ DIAGNOSTICS", lambda: self.send_command("run full system diagnostics")), ("◈ SCAN SCREEN", lambda: self.send_command("scan my screen")), ("◈ CLIPBOARD", lambda: self.send_command("analyze my clipboard")), ("❖ PROTOCOLS", self.open_protocols), ("❖ MEMORIES", self.open_memories), ("❖ MISSIONS", self.open_missions), ("❖ WORKSHOP", self.open_workshop)]
        for idx, (label, fn) in enumerate(mods):
            r, c = divmod(idx, 4)
            b = tk.Button(self.grid_frame, text=label, font=("Consolas", 8, "bold"), relief="flat", highlightthickness=1, pady=5, cursor="hand2", command=fn)
            b.grid(row=r, column=c, sticky="ew", padx=2, pady=2)
            self.grid_btns.append(b)
        for c in range(4): self.grid_frame.columnconfigure(c, weight=1)

    def apply_theme(self):
        th = self.t
        self.root.configure(bg=th["bg"])
        self.hdr.configure(bg=th["panel"])
        self.title_lbl.configure(bg=th["panel"], fg=th["accent"])
        self.clock_lbl.configure(bg=th["panel"], fg=th["text"])
        self.theme_btn.configure(bg=th["card"], fg=th["accent"], text=f"◈ {th['name']}"); self.pin_btn.configure(bg=th["accent"] if self.pinned else th["card"], fg="#030711" if self.pinned else th["accent"]); self.alert_btn.configure(bg="#ef4444" if self.alert_mode else th["card"], fg="#ffffff" if self.alert_mode else "#f87171")
        self.body.configure(bg=th["bg"])
        self.left_border.configure(bg=th["border"])
        for w in (self.left_col, self.canvas, self.eq_canvas, self.gauge_canvas, self.status_lbl, self.hint_lbl, self.ctrl_frame): w.configure(bg=th["panel"])
        self.hint_lbl.configure(fg=th["muted"]); self.sys_bar.configure(bg=th["panel"], fg=th["accent2"])
        self.mute_btn.configure(bg=th["card"], fg="#facc15")
        self.persona_btn.configure(bg=th["card"], fg="#c084fc")
        self.power_btn.configure(bg=th["card"], fg="#f87171")
        self.right_col.configure(bg=th["bg"])
        self.log_border.configure(bg=th["border"])
        self.log.configure(bg=th["panel"], fg=th["text"])
        self.log.tag_config("user_msg", foreground=th["text"], font=("Consolas", 9))
        self.log.tag_config("jarvis_msg", foreground="#ffffff", font=("Consolas", 9, "bold"))
        for f in (self.pills_frame, self.inp_frame, self.grid_frame): f.configure(bg=th["bg"])
        for b in self.pill_btns + self.grid_btns + [self.copy_btn]: b.configure(bg=th["card"], fg=th["accent"], highlightbackground=th["border"])
        self.entry.configure(bg=th["panel"], fg=th["text"], insertbackground=th["accent"], highlightbackground=th["border"])
        self.send_btn.configure(bg=th["accent"], fg="#030711")

    def toggle_alert(self):
        self.alert_mode = not self.alert_mode
        if self.alert_mode:
            self.theme_idx = 0
            self.pinned = True
            self.root.attributes("-topmost", True)
            if os.path.exists(MUTE_FLAG_FILE): os.remove(MUTE_FLAG_FILE)
            self.send_command("say Mark Eighty-Five tactical alert engaged, sir. All systems on standby.")
        self.apply_theme()
    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes("-topmost", self.pinned)
        self.apply_theme()
    def toggle_hologram(self, event=None):
        self.holo_mode = not getattr(self, "holo_mode", True)

    def cycle_theme(self): self.theme_idx = (self.theme_idx + 1) % len(THEMES); self.apply_theme()
    def cycle_persona(self):
        self.persona_idx = (self.persona_idx + 1) % len(PERSONAS)
        lbl, cmd = PERSONAS[self.persona_idx]
        self.persona_btn.config(text=f"♪ {lbl}"); self.send_command(cmd)
    def run_pill(self, cmd):
        if cmd == "__CLEAR__": self.log.configure(state="normal"); self.log.delete("1.0", "end"); self.log.configure(state="disabled")
        elif cmd == "__STOP__": subprocess.Popen(["pkill", "-9", "-f", "mpg123"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else: self.send_command(cmd)
    def copy_last_reply(self):
        if self.last_jarvis: self.root.clipboard_clear(); self.root.clipboard_append(self.last_jarvis)
    def history_up(self, _e):
        if self.cmd_history:
            self.hist_idx = max(0, self.hist_idx - 1) if self.hist_idx != -1 else len(self.cmd_history) - 1
            self.entry.delete(0, "end"); self.entry.insert(0, self.cmd_history[self.hist_idx])
    def history_down(self, _e):
        if self.cmd_history and self.hist_idx != -1:
            self.hist_idx = self.hist_idx + 1 if self.hist_idx < len(self.cmd_history) - 1 else -1
            self.entry.delete(0, "end")
            if self.hist_idx != -1: self.entry.insert(0, self.cmd_history[self.hist_idx])
    def send_input(self):
        t = self.entry.get().strip()
        if t: self.cmd_history.append(t); self.hist_idx = -1; self.entry.delete(0, "end"); self.send_command(t)
    def send_command(self, cmd):
        with open(CMD_FILE, "w") as f: f.write(cmd)
    def toggle_mute(self):
        if os.path.exists(MUTE_FLAG_FILE): os.remove(MUTE_FLAG_FILE)
        else: open(MUTE_FLAG_FILE, "w").close()
    def power_down(self):
        open(MUTE_FLAG_FILE, "w").close()
        subprocess.Popen(["systemctl", "--user", "stop", "jarvis.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["pkill", "-9", "-f", "jarvis.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.root.after(200, self.root.destroy)

    def append_chat(self, who, msg):
        ts = time.strftime("%H:%M")
        self.log.configure(state="normal")
        self.log.insert("end", f"{'▸ EESA' if who=='user' else '◈ J.A.R.V.I.S.'} [{ts}]\n  {msg}\n\n", "user_msg" if who=="user" else "jarvis_msg")
        self.log.see("end"); self.log.configure(state="disabled")

    def _gauge(self, cx, cy, pct, lbl, color):
        r = 22
        self.gauge_canvas.create_arc(cx-r, cy-r, cx+r, cy+r, start=225, extent=-270, style="arc", outline=self.t["card"], width=5)
        if pct > 1: self.gauge_canvas.create_arc(cx-r, cy-r, cx+r, cy+r, start=225, extent=-270*min(100,pct)/100, style="arc", outline=color, width=5)
        self.gauge_canvas.create_text(cx, cy-2, text=f"{int(pct)}%", fill="#fff", font=("Consolas", 8, "bold"))
        self.gauge_canvas.create_text(cx, cy+31, text=lbl, fill=color, font=("Consolas", 7, "bold"))

    def animate_visuals(self):
        self.canvas.delete("all"); cx, cy = 132, 114
        if getattr(self, "holo_mode", True) and "draw_ironman_hologram" in globals():
            w_c = self.canvas.winfo_width() or 260
            h_c = self.canvas.winfo_height() or 220
            draw_ironman_hologram(self.canvas, w_c // 2, h_c // 2 - 6, self.angle, self.t, getattr(self, "status", "ONLINE"), getattr(self, "alert_mode", False))
            self.angle = (self.angle + (7.5 if getattr(self, "alert_mode", False) else 2.2)) % 360
            self.root.after(40, self.animate_visuals)
            return
        if getattr(self, "holo_mode", True) and "draw_ironman_hologram" in globals():
            w_c = self.canvas.winfo_width() or 260
            h_c = self.canvas.winfo_height() or 220
            draw_ironman_hologram(self.canvas, w_c // 2, h_c // 2 - 6, self.angle, self.t, getattr(self, "status", "ONLINE"), getattr(self, "alert_mode", False))
            self.angle = (self.angle + (7.5 if getattr(self, "alert_mode", False) else 2.2)) % 360
            self.root.after(40, self.animate_visuals)
            return
        sc, _ = STATUS_MAP.get(self.status, (None, ""))
        primary = sc if sc else th["accent"]; glow = th["glow"]
        for gx in range(16, 264, 24): self.canvas.create_line(gx, 8, gx, 224, fill=th["grid"])
        for gy in range(16, 230, 24): self.canvas.create_line(12, gy, 252, gy, fill=th["grid"])
        pulse = min(12, self.mic_level/200.0) if self.status == "LISTENING" else 3*math.sin(self.angle*0.09)
        for off in (0, 120, 240):
            self.canvas.create_arc(cx-86, cy-86, cx+86, cy+86, start=self.angle+off, extent=80, style="arc", outline=primary, width=4)
            self.canvas.create_arc(cx-66, cy-66, cx+66, cy+66, start=-self.angle*1.6+off, extent=65, style="arc", outline=th["accent2"], width=3)
        cr = 32 + pulse * 0.5
        ho = [cx+(cr+6)*math.cos(math.radians(k*60-30)) if j%2==0 else cy+(cr+6)*math.sin(math.radians(k*60-30)) for k in range(6) for j in range(2)]
        hi = [cx+cr*math.cos(math.radians(k*60-30)) if j%2==0 else cy+cr*math.sin(math.radians(k*60-30)) for k in range(6) for j in range(2)]
        self.canvas.create_polygon(ho, outline=primary, fill=glow, width=2)
        self.canvas.create_polygon(hi, outline="#ffffff", fill=th["panel"], width=2)
        self.canvas.create_line(cx-7, cy-12, cx+9, cy-12, fill=primary, width=3.5)
        self.canvas.create_line(cx+3, cy-12, cx+3, cy+6, fill="#ffffff", width=3.5)
        self.canvas.create_arc(cx-11, cy-4, cx+3, cy+13, start=180, extent=180, style="arc", outline=th["accent2"], width=3.5)
        self.canvas.create_text(cx, cy+54, text=th.get("name", "MARK LXXXV").split(" ")[0] + " " + th.get("name", "MARK LXXXV").split(" ")[1] if len(th.get("name", "").split(" ")) > 1 else th.get("name", "MARK LXXXV"), fill=th["accent"], font=("Consolas", 8, "bold"))
        self.eq_canvas.delete("all")
        for i in range(24):
            tgt = random.uniform(6, 26) if self.status in ("LISTENING", "VOCALIZING") else 3 + 2*abs(math.sin(self.angle*0.05+i*0.35))
            self.eq_bars[i] += (tgt - self.eq_bars[i])*0.35
            x, h = 8 + i*10, self.eq_bars[i]
            self.eq_canvas.create_rectangle(x, 16-h/2, x+5, 16+h/2, fill=primary, outline="")
        self.gauge_canvas.delete("all")
        self._gauge(44, 28, self.cpu_val, "CPU LOAD", primary)
        self._gauge(124, 28, self.ram_val, "MEMORY", th["accent2"])
        self._gauge(204, 28, min(100, self.mic_level/35) if self.status=="LISTENING" else 10, "MIC GAIN", "#00ff88")
        self.angle = (self.angle + (7.5 if self.alert_mode else (4.5 if self.status in ("PROCESSING", "VOCALIZING") else 1.5))) % 360
        self.root.after(40, self.animate_visuals)

    def poll_state(self):
        self.clock_lbl.config(text=time.strftime("%I:%M:%S %p"))
        self.cpu_val, self.ram_val = psutil.cpu_percent(), psutil.virtual_memory().percent; dsk = psutil.disk_usage("/").percent; up_m = int((time.time() - psutil.boot_time()) // 60); self.sys_bar.config(text=f"DISK: {int(dsk)}%  |  UPTIME: {up_m//60}h {up_m%60}m")
        muted = os.path.exists(MUTE_FLAG_FILE)
        self.mute_btn.config(text="◉ UNMUTE MICROPHONE" if muted else "◉ MUTE MICROPHONE")
        if os.path.exists(STATE_FILE):
            try:
                st = json.load(open(STATE_FILE))
                rs = st.get("status", "STANDBY")
                self.status = "MUTED" if (muted and rs == "STANDBY") else rs
                self.mic_level = st.get("mic_level", 0)
                if st.get("user") not in ("", "--", self.last_user): self.last_user = st["user"]; self.append_chat("user", self.last_user)
                if st.get("jarvis") not in ("", self.last_jarvis): self.last_jarvis = st["jarvis"]; self.append_chat("jarvis", self.last_jarvis)
            except Exception: pass
        sc, bn = STATUS_MAP.get(self.status, (None, "ONLINE"))
        self.status_lbl.config(text=bn, fg=sc if sc else self.t["accent"])
        self.root.after(200, self.poll_state)

    def open_process_monitor(self):
        w = tk.Toplevel(self.root); w.title("PROCESS TELEMETRY"); w.geometry("380x280"); w.configure(bg=self.t["bg"])
        b = scrolledtext.ScrolledText(w, bg=self.t["panel"], fg=self.t["accent"], font=("Consolas", 9)); b.pack(fill="both", expand=True, padx=8, pady=8)
        for p in sorted(psutil.process_iter(["pid", "name", "memory_percent"]), key=lambda x: x.info.get("memory_percent") or 0, reverse=True)[:12]:
            b.insert("end", f"{p.info['pid']:<7} {p.info['memory_percent']:<6.1f}% {p.info['name']}\n")
    def open_memories(self): self._vault("MEMORY VAULT", MEM_FILE, False)
    def open_protocols(self): self._vault("PROTOCOLS", PROTO_FILE, False)
    def open_missions(self): self._vault("MISSIONS", SCHED_FILE, True)
    def _vault(self, title, path, is_list):
        th = self.t
        w = tk.Toplevel(self.root); w.title(title); w.geometry("420x320"); w.configure(bg=th["bg"])
        lb = tk.Listbox(w, bg=th["panel"], fg=th["text"], selectbackground=th["accent"], selectforeground="#030711", font=("Consolas", 9), relief="flat")
        lb.pack(fill="both", expand=True, padx=10, pady=(10, 6))
        try:
            raw = json.load(open(path)) if os.path.exists(path) else ([] if is_list else {})
        except Exception:
            raw = [] if is_list else {}
        if not is_list and isinstance(raw, list):
            raw = {f"note_{i+1}": str(x) for i, x in enumerate(raw)}
        data = raw
        keys = []
        if is_list:
            for i, x in enumerate(data):
                keys.append(i)
                lb.insert("end", f"[{x.get('time','--:--')}] {x.get('task','')}" if isinstance(x, dict) else str(x))
        else:
            for k, v in data.items(): keys.append(k); lb.insert("end", f"{k} -> {v}")
        row = tk.Frame(w, bg=th["bg"]); row.pack(fill="x", padx=10, pady=(0, 10))
        def add_it():
            if is_list:
                tm = simpledialog.askstring(title, "Time (HH:MM 24h):", parent=w)
                tk_s = simpledialog.askstring(title, "Mission task:", parent=w) if tm else None
                if tm and tk_s: data.append({"time": tm.strip(), "task": tk_s.strip(), "done": False})
            else:
                k = simpledialog.askstring(title, "Name / Trigger:", parent=w)
                v = simpledialog.askstring(title, "Fact / Command:", parent=w) if k else None
                if k and v: data[k.strip()] = v.strip()
            json.dump(data, open(path, "w"), indent=2); w.destroy(); self._vault(title, path, is_list)
        def del_it():
            s = lb.curselection()
            if s:
                if is_list: data.pop(keys[s[0]])
                else: data.pop(keys[s[0]], None)
                json.dump(data, open(path, "w"), indent=2); w.destroy(); self._vault(title, path, is_list)
        tk.Button(row, text="+ ADD", bg=th["accent"], fg="#030711", font=("Consolas", 8, "bold"), relief="flat", pady=5, command=add_it).pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(row, text="DELETE", bg=th["card"], fg="#f87171", font=("Consolas", 8, "bold"), relief="flat", pady=5, command=del_it).pack(side="left", fill="x", expand=True, padx=(3, 0))
    def open_workshop(self):
        th = self.t; os.makedirs(WORKSHOP_DIR, exist_ok=True)
        w = tk.Toplevel(self.root); w.title("MARK LXXXV WORKSHOP"); w.geometry("420x320"); w.configure(bg=th["bg"])
        lb = tk.Listbox(w, bg=th["panel"], fg=th["accent"], selectbackground=th["accent"], selectforeground="#030711", font=("Consolas", 9), relief="flat")
        lb.pack(fill="both", expand=True, padx=10, pady=(10, 6))
        for fn in sorted(os.listdir(WORKSHOP_DIR)): lb.insert("end", fn)
        row = tk.Frame(w, bg=th["bg"]); row.pack(fill="x", padx=10, pady=(0, 10))
        def new_file():
            fn = simpledialog.askstring("WORKSHOP", "File name (e.g. notes.txt):", parent=w)
            txt = simpledialog.askstring("WORKSHOP", "Content:", parent=w) if fn else None
            if fn and txt:
                open(os.path.join(WORKSHOP_DIR, fn.strip()), "w").write(txt)
                w.destroy(); self.open_workshop()
        def view_file():
            s = lb.curselection()
            if s:
                fn = lb.get(s[0])
                v = tk.Toplevel(w); v.title(fn); v.geometry("400x260"); v.configure(bg=th["bg"])
                b = scrolledtext.ScrolledText(v, bg=th["panel"], fg=th["text"], font=("Consolas", 9)); b.pack(fill="both", expand=True, padx=8, pady=8)
                b.insert("end", open(os.path.join(WORKSHOP_DIR, fn), errors="ignore").read())
        tk.Button(row, text="+ NEW FILE", bg=th["accent"], fg="#030711", font=("Consolas", 8, "bold"), relief="flat", pady=5, command=new_file).pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(row, text="OPEN FILE", bg=th["card"], fg=th["accent"], font=("Consolas", 8, "bold"), relief="flat", pady=5, command=view_file).pack(side="left", fill="x", expand=True, padx=(3, 0))

if __name__ == "__main__":
    r = tk.Tk(); JarvisHUD(r); r.mainloop()
