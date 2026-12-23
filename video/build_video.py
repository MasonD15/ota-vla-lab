#!/usr/bin/env python3
"""
Build the OTA-VLA Lab explainer video.

  python3 build_video.py tts      # narration mp3 per segment (OpenAI TTS, cached)
  python3 build_video.py frames   # PNG frames / sequences via render.py
  python3 build_video.py mux      # per-segment clips, final mp4, poster, subtitles
  python3 build_video.py all

Needs: ffmpeg + ffprobe on PATH, OPENAI_API_KEY (for the tts stage only), and a
Python with Pillow for the frame stage (set VIZ_PY, default ~/.venvs/viz/bin/python).

This is an optional authoring tool. The sim itself still has zero dependencies.
"""
import json, os, pathlib, shutil, subprocess, sys, urllib.request, urllib.error

HERE = pathlib.Path(__file__).resolve().parent
AUDIO, FRAMES, CLIPS, OUT = (HERE / d for d in ("audio", "frames", "clips", "out"))
for d in (AUDIO, FRAMES, CLIPS, OUT):
    d.mkdir(exist_ok=True)

sys.path.insert(0, str(HERE))
from script import SEGMENTS                                        # noqa: E402

W, H = 1280, 720
FPS_R = 12          # frames rendered per second of narration
FPS = 24            # output frame rate
GAP = 0.65          # seconds of silence appended to each segment
VIZ_PY = os.environ.get("VIZ_PY", os.path.expanduser("~/.venvs/viz/bin/python"))


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-2500:]}")
    return r


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    return float(r.stdout.strip())


# ----------------------------------------------------------------- narration
def tts():
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY not set")
    for seg in SEGMENTS:
        out = AUDIO / f"{seg['id']}.mp3"
        if out.exists() and out.stat().st_size > 1000:
            print(f"cached {out.name:20s} {duration(out):5.1f} s")
            continue
        body = json.dumps({
            "model": "gpt-4o-mini-tts", "voice": "onyx", "response_format": "mp3",
            "input": seg["text"],
            "instructions": "Calm, clear engineering explainer. Measured pace, confident, "
                            "slightly warm. Read numbers and units carefully. No hype, "
                            "no salesmanship.",
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/audio/speech", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                out.write_bytes(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"TTS {seg['id']}: HTTP {e.code} {e.read()[:400]}")
        print(f"{out.name:20s} {duration(out):5.1f} s")


# -------------------------------------------------------------------- frames
RENDER_DRIVER = r'''
import json, sys, pathlib
sys.path.insert(0, sys.argv[1])
import render
spec = json.loads(sys.argv[2]); outdir = pathlib.Path(sys.argv[3]); n = int(sys.argv[4])
outdir.mkdir(parents=True, exist_ok=True)
kind = spec["kind"]
here = pathlib.Path(sys.argv[1])

def seq(i):
    return outdir / f"{i:04d}.png"

if kind == "title":
    render.draw_title(seq(0), spec["title"], spec["subtitle"], spec.get("footer"))
elif kind == "slide":
    render.draw_slide(seq(0), spec["title"], spec["rows"], spec.get("note"))
elif kind == "outro":
    render.draw_outro(seq(0))
elif kind == "points":
    pts = [tuple(p) for p in spec["points"]]
    for i in range(n):
        t = i / max(1, n - 1)
        reveal = min(len(pts), 1 + int(t / 0.45 * len(pts)))
        render.draw_points(seq(i), spec["title"], pts, reveal=reveal)
elif kind == "eyes":
    for i in range(n):
        t = i / max(1, n - 1)
        render.draw_eyes(seq(i), reveal=min(3, 1 + int(t / 0.40 * 3)))
elif kind == "stack":
    for i in range(n):
        t = i / max(1, n - 1)
        reveal = min(4, 1 + int(t / 0.55 * 4))
        render.draw_stack(seq(i), reveal=reveal, flow=(t * 2.0 if reveal >= 4 else 0.0))
elif kind == "shot":
    src = (here / spec["src"]).resolve()
    for i in range(n):
        t = i / max(1, n - 1)
        render.draw_shot(seq(i), src, t, spec.get("zoom0", 1.04), spec.get("zoom1", 1.20),
                         spec.get("caption"))
elif kind == "replay":
    rp = render.Replay()
    t0, t1 = spec["t0"], spec["t1"]
    for i in range(n):
        f = i / max(1, n - 1)
        rp.frame(seq(i), t0 + (t1 - t0) * f, spec.get("label", ""))
else:
    raise SystemExit("unknown visual kind: " + kind)
print(kind, len(list(outdir.glob("*.png"))), "frames")
'''


def frames():
    driver = HERE / ".render_driver.py"
    driver.write_text(RENDER_DRIVER)
    for seg in SEGMENTS:
        a = AUDIO / f"{seg['id']}.mp3"
        if not a.exists():
            raise SystemExit(f"missing narration for {seg['id']} — run the tts stage first")
        d = FRAMES / seg["id"]
        spec = seg["visual"]
        static = spec["kind"] in ("title", "slide", "outro")
        n = 1 if static else max(2, int((duration(a) + GAP) * FPS_R))
        have = len(list(d.glob("*.png"))) if d.exists() else 0
        if have >= n:
            print(f"{seg['id']:18s} {spec['kind']:8s} {have:4d} frames (cached)")
            continue
        print(f"{seg['id']:18s} {spec['kind']:8s} rendering {n} ...", flush=True)
        run([VIZ_PY, driver, str(HERE), json.dumps(spec), str(d), str(n)])
    driver.unlink(missing_ok=True)


# ----------------------------------------------------------------------- mux
def srt_time(sec):
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


def mux():
    clips, srt, clock = [], [], 0.0
    for idx, seg in enumerate(SEGMENTS, 1):
        a = AUDIO / f"{seg['id']}.mp3"
        d = FRAMES / seg["id"]
        dur = duration(a) + GAP
        out = CLIPS / f"{seg['id']}.mp4"
        pngs = sorted(d.glob("*.png"))
        if not pngs:
            raise SystemExit(f"no frames for {seg['id']}")

        pad = ["-filter_complex", f"[1:a]apad=pad_dur={GAP}[a]", "-map", "0:v", "-map", "[a]"]
        if len(pngs) == 1:
            vin = ["-loop", "1", "-framerate", str(FPS), "-i", pngs[0]]
        else:
            vin = ["-framerate", str(FPS_R), "-i", d / "%04d.png"]
        run(["ffmpeg", "-y", *vin, "-i", a, *pad,
             "-t", f"{dur:.3f}", "-r", str(FPS),
             "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                    f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-b:a", "128k", "-shortest", out])
        clips.append(out)

        srt.append(f"{idx}\n{srt_time(clock)} --> {srt_time(clock + dur - 0.25)}\n"
                   f"{seg['text']}\n")
        clock += dur
        print(f"{seg['id']:18s} {dur:5.1f} s  -> {out.name}")

    listf = OUT / "concat.txt"
    listf.write_text("".join(f"file '{c}'\n" for c in clips))
    final = OUT / "ota_vla_lab_explainer.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listf,
         "-c", "copy", "-movflags", "+faststart", final])

    (OUT / "ota_vla_lab_explainer.srt").write_text("\n".join(srt))

    # what the README links to lives in docs/ and is committed
    docs = HERE.parent / "docs"
    poster = docs / "explainer_poster.png"
    run(["ffmpeg", "-y", "-ss", "188", "-i", final, "-frames:v", "1", poster])
    shutil.copy(final, docs / final.name)
    shutil.copy(OUT / "ota_vla_lab_explainer.srt", docs / "ota_vla_lab_explainer.srt")

    total = duration(final)
    mb = final.stat().st_size / 1e6
    print(f"\n{final}  {int(total//60)}m{int(total%60):02d}s  {mb:.1f} MB")
    print(f"published -> {docs / final.name}  +  .srt  +  {poster.name}")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("tts", "all"):
        tts()
    if stage in ("frames", "all"):
        frames()
    if stage in ("mux", "all"):
        mux()
