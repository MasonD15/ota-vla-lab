#!/usr/bin/env python3
"""
A/B harness: run the sim headlessly and score it.

    python3 tools/ab_runner.py --seeds 5 --arms bare,full --model gpt-5.6-luna

Each trial launches a headless Chrome against sim.html with ?seed=&prompt=&auto=1,
watches the session log until the rover answers (or the timeout), then grades the
answer against the ground truth the log already records.

The seed matters: both arms face the SAME worlds, so the comparison is between
prompts and not between luck.

Requires the sim server to be running on :8321.
"""
import argparse, json, pathlib, re, subprocess, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BASE = "http://127.0.0.1:8321/sim.html"


def newest_session(after_ts):
    """The server writes into whichever project is active, and `active()` falls back
    to the first project alphabetically when state.json is absent (as it is in a
    fresh worktree). So look across all of them rather than guessing."""
    files = [f for f in PROJECTS.glob("*/sessions/*.jsonl")
             if f.stat().st_mtime >= after_ts - 1]
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def read_jsonl(f):
    out = []
    try:
        for line in f.read_text().splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass                       # a half-written final line
    except FileNotFoundError:
        pass
    return out


def grade(answer, secret):
    """Mirror of gradeAnswer() in sim.html."""
    if not answer or not secret:
        return False
    def as_num(v):
        if v is None:
            return None
        m = re.search(r"-?\d+", str(v))
        return int(m.group()) if m else None
    if secret.get("mode") == "survey":
        rep = {str(k).lower(): as_num(v) for k, v in (answer.get("blocks") or {}).items()}
        return all(rep.get(b["name"]) == b["number"] for b in secret["blocks"])
    return (as_num(answer.get("number")) == secret.get("number")
            and secret.get("color", "") in str(answer.get("color", "")).lower())


def trial(seed, arm, model, mission, timeout_s, poll=3.0):
    started = time.time()
    url = f"{BASE}?seed={seed}&prompt={arm}&model={model}&mission={mission}&auto=1"
    # The sim drives itself from requestAnimationFrame. Under --headless=new on macOS
    # the vsync source fails (CVDisplayLinkCreateWithCGDisplay), rAF never fires and
    # nothing ticks. Old headless under a virtual-time budget does run it, and since
    # every think blocks on a real fetch, virtual time pauses there and the cadence
    # stays close to real. The budget is the in-sim time limit; it exits early once
    # the mission stops and no timers remain.
    proc = subprocess.Popen(
        [CHROME, "--headless", "--dump-dom", f"--virtual-time-budget={int(timeout_s * 1000)}", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        proc.wait(timeout=timeout_s * 6 + 60)      # wall clock runs longer than sim time
    except subprocess.TimeoutExpired:
        proc.kill()

    f = newest_session(started)
    rows = read_jsonl(f) if f else []
    thinks = [r for r in rows if r.get("type") == "think"]
    secret = next((r.get("secret") for r in rows if r.get("type") == "session_start"), None)
    ans = next((t["cmd"]["answer"] for t in thinks if (t.get("cmd") or {}).get("answer")), None)
    status = ("success" if grade(ans, secret) else "wrong") if ans else "timeout"
    errs = [r for r in rows if r.get("type") == "error"]
    return {
        "seed": seed, "arm": arm, "model": model, "mission": mission,
        "status": status, "answer": ans,
        "secret": (f"{secret.get('color')}={secret.get('number')}@{secret.get('face')}"
                   if secret and secret.get("mode") != "survey" else
                   (",".join(f"{b['name']}={b['number']}" for b in secret["blocks"]) if secret else None)),
        "thinks": len(thinks),
        "seconds": round(time.time() - started, 1),
        "cost_usd": round(sum(t.get("cost_usd") or 0 for t in thinks), 5),
        "collisions": sum(1 for t in thinks for e in (t.get("events") or [])
                          if e.get("type") == "collision"),
        "rejections": sum(1 for t in thinks for e in (t.get("events") or [])
                          if e.get("type") == "path_rejected"),
        "errors": len(errs),
        "prompt_chars": thinks[0].get("prompt_chars") if thinks else None,
        "log": f.name if f else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--arms", default="bare,full")
    ap.add_argument("--model", default="gpt-5.6-luna")
    ap.add_argument("--mission", default="hunt", choices=["hunt", "survey"])
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    seeds = [int(s) for s in a.seeds.split(",")] if "," in a.seeds else list(range(1, int(a.seeds) + 1))
    arms = a.arms.split(",")
    rows = []
    for seed in seeds:
        for arm in arms:
            print(f"-> seed {seed}  arm {arm:4s} ...", flush=True, end=" ")
            r = trial(seed, arm, a.model, a.mission, a.timeout)
            rows.append(r)
            print(f"{r['status']:8s} {r['thinks']:3d} thinks  {r['seconds']:6.1f}s  "
                  f"${r['cost_usd']:.4f}  (secret {r['secret']}, said {r['answer']})", flush=True)

    print("\n=== summary ===")
    for arm in arms:
        a_rows = [r for r in rows if r["arm"] == arm]
        ok = [r for r in a_rows if r["status"] == "success"]
        print(f"{arm:5s}  solved {len(ok)}/{len(a_rows)}"
              f"  median thinks {sorted(r['thinks'] for r in ok)[len(ok)//2] if ok else '-'}"
              f"  median s {sorted(r['seconds'] for r in ok)[len(ok)//2] if ok else '-'}"
              f"  total ${sum(r['cost_usd'] for r in a_rows):.4f}"
              f"  collisions {sum(r['collisions'] for r in a_rows)}"
              f"  rejections {sum(r['rejections'] for r in a_rows)}")

    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rows, indent=1))
        print("wrote", a.out)


if __name__ == "__main__":
    main()
