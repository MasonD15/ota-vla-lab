# video/ — the explainer

Builds `ota_vla_lab_explainer.mp4`, a ~5 minute walkthrough of what this project
is and what the rover is actually doing.

**This is an optional authoring tool.** The sim itself still has zero
dependencies; nothing in here is needed to run `server.py`.

## The honest part

The run segments are not an animation of a plausible mission. They are
[`replay_win.json`](replay_win.json), a verbatim export of session
`20260903-083316` — the win recorded in [`../NOTABLE_MOMENTS.md`](../NOTABLE_MOMENTS.md) #2.
Redrawn from that file, frame by frame:

- every rover pose (interpolated between the 26 think-time samples)
- the landmark positions **as the model estimated them**, not where the blocks
  really are (watch "blue block" creep toward truth as occupancy snapping refines it,
  and note that it called the purple block "pink" for the whole run)
- every `follow_waypoints` path it plotted, dashed, exactly as submitted
- every pre-flight rejection, marked with a red X at the coordinate code named
- the sentence it actually said at that moment, its own success check, and the
  running token cost

If you want to check any of it, the source log line is one `jq` away.

## Build

```bash
export OPENAI_API_KEY=sk-...            # for the narration stage only
python3 build_video.py tts              # 14 narration mp3s  (~2 cents, cached)
python3 build_video.py frames           # ~2500 PNGs via render.py
python3 build_video.py mux              # clips -> mp4 + srt + poster
python3 build_video.py all
```

Requirements: `ffmpeg`/`ffprobe` on PATH, and a Python with Pillow for the frame
stage. Point `VIZ_PY` at it if it is not `~/.venvs/viz/bin/python`:

```bash
python3 -m venv ~/.venvs/viz && ~/.venvs/viz/bin/pip install pillow
```

Each stage caches, so re-running `all` after a script tweak only redoes what changed.
Delete `audio/<id>.mp3` to force a line to be re-spoken, or `frames/<id>/` to redraw it.

## Files

| file | what |
|---|---|
| `script.py` | narration text + visual plan, one entry per segment. **Every spoken number is measured** — if you change a figure in the repo, change it here. |
| `render.py` | all frame drawing (Pillow): title cards, stat slides, the layer diagram, the screenshot pan, and the `Replay` class |
| `replay_win.json` | the exported winning session (committed so the video is rebuildable without the gitignored `sessions/` folder) |
| `build_video.py` | TTS → frames → ffmpeg mux, plus the `.srt` and the README poster frame |
| `audio/ frames/ clips/ out/` | build artifacts (gitignored) |

## Re-exporting a different run

`replay_win.json` was produced from a raw session log; the schema it needs is
`session_start` + `plan` + N `think` records, which is what `session_log()`
already writes. To feature a different run, export the same fields from
`projects/<p>/sessions/<stamp>.jsonl` and update `blocks` to match that world's
`buildWorld` geometry.
