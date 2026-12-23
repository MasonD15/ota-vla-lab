#!/usr/bin/env python3
"""
Frame renderer for the OTA-VLA Lab explainer video.

Pure Pillow. Every "replay" frame is drawn from `replay_win.json`, which is a
verbatim export of the winning session's own log — poses, landmark estimates,
plotted waypoints, pre-flight rejections and spoken lines are the real ones.

Used by build_video.py; not needed to run the sim.
"""
import json, math, pathlib, re
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
W, H = 1280, 720

BG      = (13, 16, 21)
PANEL   = (19, 23, 31)
EDGE    = (38, 46, 58)
TEXT    = (201, 211, 224)
DIM     = (143, 162, 184)
FAINT   = (95, 113, 136)
BLUE    = (59, 130, 246)
GOLD    = (230, 180, 34)
GREEN   = (74, 222, 128)
RED     = (226, 87, 77)

F_T = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
F_B = "/System/Library/Fonts/Supplemental/Arial.ttf"
F_M = "/System/Library/Fonts/Menlo.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


def new_frame():
    return Image.new("RGB", (W, H), BG)


def wrap(dr, text, fnt, width):
    out, line = [], ""
    for word in (text or "").split():
        trial = (line + " " + word).strip()
        if dr.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            if line:
                out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def panel(dr, box, fill=PANEL, outline=EDGE, r=12):
    dr.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=1)


def kicker(dr, x, y, text, col=GOLD):
    dr.text((x, y), text.upper(), font=font(F_T, 13), fill=col)


# --------------------------------------------------------------- title card
def draw_title(path, title, subtitle, footer=None):
    im = new_frame(); dr = ImageDraw.Draw(im)
    for i in range(H):                                   # soft vertical wash
        t = i / H
        dr.line([(0, i), (W, i)], fill=(int(13 + 9 * t), int(16 + 11 * t), int(21 + 16 * t)))
    ft = font(F_T, 62); fs = font(F_B, 26)
    tw = dr.textlength(title, font=ft)
    dr.text(((W - tw) / 2, 258), title, font=ft, fill=(240, 244, 250))
    dr.line((W / 2 - 150, 346, W / 2 + 150, 346), fill=BLUE, width=3)
    for i, line in enumerate(wrap(dr, subtitle, fs, 820)):
        lw = dr.textlength(line, font=fs)
        dr.text(((W - lw) / 2, 372 + i * 36), line, font=fs, fill=DIM)
    if footer:
        fm = font(F_M, 18)
        fw = dr.textlength(footer, font=fm)
        dr.text(((W - fw) / 2, 612), footer, font=fm, fill=FAINT)
    im.save(path)


# --------------------------------------------------------------- stat slide
def draw_slide(path, title, rows, note=None):
    im = new_frame(); dr = ImageDraw.Draw(im)
    dr.text((80, 62), title, font=font(F_T, 42), fill=(233, 238, 245))
    dr.line((80, 126, W - 80, 126), fill=BLUE, width=3)
    fr = font(F_B, 25); fm = font(F_M, 26)
    y = 176
    step = min(74, (H - (300 if note else 240)) // max(1, len(rows)))
    for label, value in rows:
        col = RED if "FAIL" in str(value) else (GREEN if str(value).startswith("+") else BLUE)
        for i, line in enumerate(wrap(dr, label, fr, 760)):
            dr.text((80, y + i * 30), line, font=fr, fill=(176, 186, 200))
        vw = dr.textlength(str(value), font=fm)
        dr.text((W - 80 - vw, y - 3), str(value), font=fm, fill=col)
        y += step
        dr.line((80, y - 14, W - 80, y - 14), fill=(42, 50, 62), width=1)
    if note:
        fn = font(F_B, 21)
        for i, line in enumerate(wrap(dr, note, fn, W - 160)):
            dr.text((80, H - 118 + i * 30), line, font=fn, fill=FAINT)
    im.save(path)


# --------------------------------------------------------------- bullet slide
def draw_points(path, title, points, reveal=None):
    im = new_frame(); dr = ImageDraw.Draw(im)
    dr.text((80, 62), title, font=font(F_T, 42), fill=(233, 238, 245))
    dr.line((80, 126, W - 80, 126), fill=BLUE, width=3)
    fh = font(F_T, 27); fb = font(F_B, 23)
    y = 182
    n = len(points) if reveal is None else reveal
    for idx, (head, body) in enumerate(points):
        on = idx < n
        hcol = (233, 238, 245) if on else (44, 52, 64)
        bcol = DIM if on else (36, 43, 54)
        dr.rounded_rectangle((80, y - 10, W - 80, y + 92), radius=10,
                             fill=(23, 28, 36) if on else (16, 20, 26),
                             outline=(48, 58, 72) if on else (26, 32, 40), width=1)
        dr.text((100, y + 4), head, font=fh, fill=hcol)
        for i, line in enumerate(wrap(dr, body, fb, W - 220)):
            if i < 2:
                dr.text((100, y + 40 + i * 27), line, font=fb, fill=bcol)
        y += 114
    im.save(path)


# --------------------------------------------------------------- image pan
def draw_shot(path, src, t, zoom0=1.04, zoom1=1.20, caption=None):
    base = Image.open(src).convert("RGB")
    bw, bh = base.size
    z = zoom0 + (zoom1 - zoom0) * t
    cw, ch = bw / z, bh / z
    # drift gently right-to-left across the UI
    cx = bw / 2 + (bw - cw) * 0.18 * (t - 0.5)
    cy = bh / 2 + (bh - ch) * 0.10 * (t - 0.5)
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    im = base.resize((W, H), Image.LANCZOS, box=box)
    if caption:
        dr = ImageDraw.Draw(im, "RGBA")
        dr.rectangle((0, H - 92, W, H), fill=(10, 13, 18, 214))
        fc = font(F_B, 24)
        for i, line in enumerate(wrap(dr, caption, fc, W - 120)[:2]):
            dr.text((60, H - 74 + i * 30), line, font=fc, fill=TEXT)
    im.save(path)


# --------------------------------------------------------------- the stack
LAYERS = [
    ("PLANNER", "LLM · gpt-4.1 · once per mission",
     "mission text -> numbered steps, each with a condition code can check", BLUE),
    ("THINKER", "LLM · vision · ~0.3 Hz",
     "camera frame + self-built map -> one action call + its own success check", GOLD),
    ("MOTION LAYER", "code · 60 Hz",
     "move / turn / face / goto / scan / follow_waypoints / continue, with measured progress", GREEN),
    ("PHYSICS & SAFETY", "code · every frame",
     "slew-limited motors, watchdog, collisions, pre-flight path validation", (150, 160, 175)),
]


def draw_stack(path, reveal=4, flow=0.0):
    im = new_frame(); dr = ImageDraw.Draw(im)
    dr.text((80, 56), "Four layers, top to bottom", font=font(F_T, 40), fill=(233, 238, 245))
    dr.line((80, 118, W - 80, 118), fill=BLUE, width=3)
    fh, fs, fb = font(F_T, 26), font(F_M, 16), font(F_B, 20)
    y = 158
    boxes = []
    for i, (name, meta, body, col) in enumerate(LAYERS):
        on = i < reveal
        bc = col if on else (40, 48, 60)
        dr.rounded_rectangle((110, y, W - 110, y + 112), radius=12,
                             fill=(22, 27, 35) if on else (16, 20, 26), outline=bc, width=2 if on else 1)
        dr.rounded_rectangle((110, y, 118, y + 112), radius=4, fill=bc)
        dr.text((142, y + 16), name, font=fh, fill=(236, 240, 246) if on else (44, 52, 64))
        mw = dr.textlength(meta, font=fs)
        dr.text((W - 134 - mw, y + 22), meta, font=fs, fill=bc if on else (40, 48, 60))
        for k, line in enumerate(wrap(dr, body, fb, W - 300)[:2]):
            dr.text((142, y + 54 + k * 26), line, font=fb, fill=DIM if on else (34, 41, 51))
        boxes.append((y, y + 112))
        y += 134
    # the descending command / ascending telemetry pulse
    if flow > 0:
        top, bot = boxes[0][0], boxes[-1][1]
        py = top + (bot - top) * (flow % 1.0)
        dr.ellipse((W - 78, py - 5, W - 68, py + 5), fill=BLUE)
        dr.ellipse((82, bot - (bot - top) * (flow % 1.0) - 5, 92, bot - (bot - top) * (flow % 1.0) + 5), fill=GOLD)
    dr.text((80, H - 44), "command flows down  ·  telemetry and frames flow up",
            font=font(F_B, 19), fill=FAINT)
    im.save(path)


# --------------------------------------------------------------- what it sees
def draw_eyes(path, reveal=3):
    im = new_frame(); dr = ImageDraw.Draw(im)
    dr.text((80, 56), "Everything the model is given", font=font(F_T, 40), fill=(233, 238, 245))
    dr.line((80, 118, W - 80, 118), fill=BLUE, width=3)
    cols = [
        ("one camera frame", "320x240 from the rover's own eye. No ground truth, no map of the world, no object list.", BLUE),
        ("its own map", "tri-state occupancy it built itself: never-seen / seen-free / obstacle. Walls cast real vision shadows.", GOLD),
        ("telemetry", "ultrasonic ranges, heading, advance budget, coverage percent, collisions, what it did in the last 15s.", GREEN),
    ]
    x = 90
    for i, (head, body, col) in enumerate(cols):
        on = i < reveal
        bw_ = 356
        dr.rounded_rectangle((x, 170, x + bw_, 560), radius=14,
                             fill=(21, 26, 34) if on else (15, 19, 25),
                             outline=col if on else (36, 44, 56), width=2 if on else 1)
        dr.text((x + 22, 192), head, font=font(F_T, 25), fill=(236, 240, 246) if on else (44, 52, 64))
        dr.line((x + 22, 228, x + bw_ - 22, 228), fill=col if on else (36, 44, 56), width=2)
        if on:
            # a small glyph per column
            if i == 0:
                dr.rounded_rectangle((x + 60, 258, x + 296, 436), radius=8, fill=(12, 15, 20), outline=(48, 58, 72))
                dr.rectangle((x + 150, 330, x + 206, 386), fill=(47, 111, 224))
                dr.text((x + 170, 348), "4", font=font(F_T, 26), fill=(240, 244, 250))
            elif i == 1:
                for r in range(9):
                    for c in range(9):
                        v = (r * 7 + c * 3) % 5
                        fillc = (26, 32, 40) if v == 0 else ((41, 56, 76) if v < 3 else (74, 92, 120))
                        dr.rectangle((x + 60 + c * 26, 258 + r * 20, x + 82 + c * 26, 274 + r * 20), fill=fillc)
            else:
                fm = font(F_M, 17)
                for k, row in enumerate(["front   2290 mm", "left30  1710 mm", "heading    0 deg",
                                         "budget  1670 mm", "coverage    19 %", "collisions     0"]):
                    dr.text((x + 60, 262 + k * 29), row, font=fm, fill=(129, 150, 173))
            for k, line in enumerate(wrap(dr, body, font(F_B, 20), bw_ - 44)[:4]):
                dr.text((x + 22, 456 + k * 26), line, font=font(F_B, 20), fill=DIM)
        x += 376
    dr.text((80, H - 52), "No object inventory appears in any prompt. The names you hear are the model's own.",
            font=font(F_B, 20), fill=FAINT)
    im.save(path)


# --------------------------------------------------------------- replay
class Replay:
    def __init__(self, data_path=None):
        self.d = json.loads(pathlib.Path(data_path or (HERE / "replay_win.json")).read_text())
        self.thinks = self.d["thinks"]
        self.arena = self.d["arena_mm"]
        # arena panel geometry (must clear the meter strip at y=600)
        self.ax0, self.ay0, self.aside = 54, 136, 448
        self.sc = self.aside / self.arena

    def X(self, x):   # world mm -> px   (+x right)
        return self.ax0 + (x + self.arena / 2) * self.sc

    def Y(self, y):   # world mm -> px   (+y up)
        return self.ay0 + (self.arena / 2 - y) * self.sc

    def at(self, t):
        """think index active at run-time t, plus interpolated pose."""
        th = self.thinks
        if t <= th[0]["t"]:
            return 0, th[0]["pose"]
        for i in range(len(th) - 1):
            a, b = th[i], th[i + 1]
            if a["t"] <= t < b["t"]:
                f = (t - a["t"]) / max(1e-6, b["t"] - a["t"])
                f = 0.5 - 0.5 * math.cos(math.pi * min(1.0, f * 1.35))   # ease, settle early
                pa, pb = a["pose"], b["pose"]
                dth = (pb["th_deg"] - pa["th_deg"] + 180) % 360 - 180
                return i, {"x": pa["x"] + (pb["x"] - pa["x"]) * f,
                           "y": pa["y"] + (pb["y"] - pa["y"]) * f,
                           "th_deg": pa["th_deg"] + dth * f}
        return len(th) - 1, th[-1]["pose"]

    # ---- pieces of the arena view
    def _floor(self, dr):
        dr.rounded_rectangle((self.ax0 - 10, self.ay0 - 10, self.ax0 + self.aside + 10,
                              self.ay0 + self.aside + 10), radius=10, fill=(16, 20, 26), outline=EDGE)
        n = 12
        cell = self.aside / n
        for r in range(n):
            for c in range(n):
                if (r + c) % 2 == 0:
                    dr.rectangle((self.ax0 + c * cell, self.ay0 + r * cell,
                                  self.ax0 + (c + 1) * cell, self.ay0 + (r + 1) * cell), fill=(21, 26, 33))
        dr.rectangle((self.ax0, self.ay0, self.ax0 + self.aside, self.ay0 + self.aside),
                     outline=(70, 84, 104), width=2)

    def _blocks(self, dr):
        for b in self.d["blocks"]:
            hw, hd = b["w"] / 2 * self.sc, b["d"] / 2 * self.sc
            cx, cy = self.X(b["x"]), self.Y(b["y"])
            col = tuple(int(b["color"][i:i + 2], 16) for i in (1, 3, 5))
            dr.rectangle((cx - hw, cy - hd, cx + hw, cy + hd), fill=col, outline=(240, 244, 250))
            if b["name"] == self.d["secret"]["color"]:
                dr.ellipse((cx - hw - 7, cy - hd - 7, cx + hw + 7, cy + hd + 7), outline=col, width=1)

    def _trail(self, dr, upto_t):
        pts = [(self.X(p["pose"]["x"]), self.Y(p["pose"]["y"])) for p in self.thinks if p["t"] <= upto_t]
        i, pose = self.at(upto_t)
        pts.append((self.X(pose["x"]), self.Y(pose["y"])))
        if len(pts) > 1:
            dr.line(pts, fill=(52, 86, 140), width=3, joint="curve")
        for p in pts[:-1]:
            dr.ellipse((p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2), fill=(70, 110, 170))

    def _rover(self, dr, pose):
        cx, cy = self.X(pose["x"]), self.Y(pose["y"])
        r = 110 * self.sc + 3
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(226, 232, 240), outline=(120, 140, 170))
        a = math.radians(pose["th_deg"])
        tip = (cx + math.cos(a) * r * 2.1, cy - math.sin(a) * r * 2.1)
        l = (cx + math.cos(a + 2.5) * r, cy - math.sin(a + 2.5) * r)
        rr = (cx + math.cos(a - 2.5) * r, cy - math.sin(a - 2.5) * r)
        dr.polygon([tip, l, rr], fill=GOLD)

    def _landmarks(self, dr, idx):
        for lm in self.thinks[idx]["map_landmarks"]:
            cx, cy = self.X(lm["x"]), self.Y(lm["y"])
            dr.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), outline=GOLD, width=2)
            dr.line((cx - 13, cy, cx + 13, cy), fill=GOLD)
            dr.line((cx, cy - 13, cx, cy + 13), fill=GOLD)
            dr.text((cx + 15, cy - 8), lm["label"], font=font(F_B, 15), fill=GOLD)

    def _waypoints(self, dr, idx):
        act = self.thinks[idx]["action"] or {}
        if act.get("name") != "follow_waypoints":
            return
        pts = [(self.X(p["x"]), self.Y(p["y"])) for p in act.get("args", {}).get("points", [])]
        prev = None
        for p in pts:
            if prev:
                # dashed segment
                steps = max(2, int(math.dist(prev, p) / 9))
                for s in range(steps):
                    if s % 2:
                        continue
                    f0, f1 = s / steps, (s + 1) / steps
                    dr.line([(prev[0] + (p[0] - prev[0]) * f0, prev[1] + (p[1] - prev[1]) * f0),
                             (prev[0] + (p[0] - prev[0]) * f1, prev[1] + (p[1] - prev[1]) * f1)],
                            fill=(120, 170, 255), width=2)
            dr.ellipse((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), outline=(150, 190, 255), width=2)
            prev = p

    def _rejections(self, dr, idx):
        for ev in self.thinks[idx]["events"]:
            if ev["type"] != "path_rejected":
                continue
            m = re.search(r"\(([-\d.]+),\s*([-\d.]+)\)", ev["detail"])
            if not m:
                continue
            cx, cy = self.X(float(m.group(1))), self.Y(float(m.group(2)))
            dr.line((cx - 8, cy - 8, cx + 8, cy + 8), fill=RED, width=3)
            dr.line((cx - 8, cy + 8, cx + 8, cy - 8), fill=RED, width=3)

    def frame(self, path, t, phase_label=""):
        im = new_frame(); dr = ImageDraw.Draw(im)
        idx, pose = self.at(t)
        th = self.thinks[idx]

        kicker(dr, 44, 44, "replayed from the run's own log  ·  session 20260903-083316")
        dr.text((44, 68), "A real win, start to finish", font=font(F_T, 34), fill=(233, 238, 245))

        self._floor(dr)
        self._blocks(dr)
        self._waypoints(dr, idx)
        self._rejections(dr, idx)
        self._trail(dr, t)
        self._landmarks(dr, idx)
        self._rover(dr, pose)

        # ---- right column
        px0, px1 = 574, W - 44
        panel(dr, (px0, 136, px1, 584))
        act = (th["action"] or {}).get("name") or "answer"
        acol = {"follow_waypoints": BLUE, "continue": GREEN, "rotate_until_clear": GOLD,
                "answer": GREEN}.get(act, DIM)
        dr.text((px0 + 22, 158), f"THINK {idx + 1} / {len(self.thinks)}", font=font(F_M, 17), fill=FAINT)
        tw = dr.textlength(f"t+{th['t']:.0f}s", font=font(F_M, 17))
        dr.text((px1 - 22 - tw, 158), f"t+{th['t']:.0f}s", font=font(F_M, 17), fill=FAINT)

        aw = dr.textlength(act, font=font(F_M, 20)) + 24
        dr.rounded_rectangle((px0 + 22, 188, px0 + 22 + aw, 222), radius=8, fill=(24, 31, 41), outline=acol)
        dr.text((px0 + 34, 194), act, font=font(F_M, 20), fill=acol)

        y = 244
        for line in wrap(dr, th["say"] or "", font(F_B, 22), px1 - px0 - 44)[:4]:
            dr.text((px0 + 22, y), line, font=font(F_B, 22), fill=TEXT)
            y += 29

        y += 10
        for ev in th["events"][:2]:
            mark = {"path_rejected": ("code rejected the path", RED),
                    "collision": ("collision", RED),
                    "path_plotted": ("pre-flight clear", GREEN),
                    "step_auto_done": ("step check passed", GREEN),
                    "waypoints_done": ("path complete", GREEN),
                    "note": ("map note written", GOLD),
                    "action_done": ("action done", DIM),
                    "action_blocked": ("action stopped", RED)}.get(ev["type"])
            if not mark:
                continue
            dr.text((px0 + 22, y), f"- {mark[0]}", font=font(F_M, 17), fill=mark[1])
            y += 25

        if th["check"]:
            y += 6
            dr.text((px0 + 22, y), "its own success check:", font=font(F_M, 15), fill=FAINT); y += 22
            for line in wrap(dr, f'"{th["check"]}"', font(F_B, 19), px1 - px0 - 44)[:2]:
                dr.text((px0 + 22, y), line, font=font(F_B, 19), fill=(176, 186, 200)); y += 24

        if th["answer"]:
            dr.rounded_rectangle((px0 + 22, 492, px1 - 22, 564), radius=10, fill=(18, 38, 26), outline=GREEN)
            dr.text((px0 + 40, 506), f'answer: number {th["answer"]["number"]}, {th["answer"]["color"]}',
                    font=font(F_T, 25), fill=GREEN)
            truth = self.d["secret"]
            ok = truth["number"] == th["answer"]["number"] and truth["color"] == th["answer"]["color"]
            dr.text((px0 + 40, 534), "CORRECT" if ok else "wrong", font=font(F_M, 18), fill=GREEN if ok else RED)

        # ---- meter strip
        panel(dr, (44, 600, W - 44, 676))
        stats = [("elapsed", f"{th['t']:.0f} s"), ("thinks", f"{idx + 1}"),
                 ("spent", f"${th['cost_cum']:.4f}"), ("map seen", f"{th['coverage_pct']}%"),
                 ("front", f"{th['front_mm']} mm"), ("latency", f"{(th['latency_ms'] or 0)/1000:.1f} s")]
        sx = 72
        for name, val in stats:
            dr.text((sx, 614), name.upper(), font=font(F_T, 13), fill=FAINT)
            dr.text((sx, 636), val, font=font(F_M, 23), fill=TEXT)
            sx += 196
        # timeline
        total = self.thinks[-1]["t"]
        dr.line((44, 690, W - 44, 690), fill=(36, 44, 56), width=3)
        dr.line((44, 690, 44 + (W - 88) * min(1.0, t / total), 690), fill=BLUE, width=3)

        if phase_label:
            pw = dr.textlength(phase_label, font=font(F_T, 17))
            dr.rounded_rectangle((W - 44 - pw - 26, 68, W - 44, 104), radius=9,
                                 fill=(24, 31, 41), outline=EDGE)
            dr.text((W - 44 - pw - 13, 78), phase_label, font=font(F_T, 17), fill=GOLD)

        im.save(path)


# --------------------------------------------------------------- outro
def draw_outro(path):
    im = new_frame(); dr = ImageDraw.Draw(im)
    dr.text((80, 70), "Run it yourself", font=font(F_T, 46), fill=(233, 238, 245))
    dr.line((80, 138, W - 80, 138), fill=BLUE, width=3)
    panel(dr, (80, 186, W - 80, 384), fill=(16, 20, 26))
    fm = font(F_M, 25)
    for i, line in enumerate(["git clone https://github.com/MasonD15/ota-vla-lab.git",
                              "cd ota-vla-lab", "python3 server.py",
                              "open http://127.0.0.1:8321/sim.html"]):
        dr.text((112, 212 + i * 42), ("$ " if i < 3 else "> ") + line, font=fm,
                fill=TEXT if i < 3 else DIM)
    fb = font(F_B, 23)
    for i, line in enumerate([
            "No pip installs. Paste your own OpenAI API key into the panel that greets you,",
            "press Start autopilot, and watch it think. A full two-minute hunt costs about two cents.",
            "QUICKSTART.md has the troubleshooting table. LAB_NOTES.md has every failure that got us here."]):
        dr.text((80, 424 + i * 34), line, font=fb, fill=DIM)
    dr.text((80, 614), "github.com/MasonD15/ota-vla-lab", font=font(F_T, 28), fill=BLUE)
    dr.text((80, 652), "MIT  ·  Mason DuPree", font=font(F_B, 20), fill=FAINT)
    im.save(path)
