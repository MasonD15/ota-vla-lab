# Quickstart — from zero to a rover hunting a number

**Time: about 3 minutes.** No `pip install`, no build step, no Docker. You need
Python 3.9+, a modern browser, and your own OpenAI API key.

> **Why a key?** The rover has no trained policy network. Its "brain" is a live
> call to an LLM over the internet, once every few seconds. That call is the
> experiment. Without a key the world still loads and you can fly the camera
> around, but nothing will drive itself.

---

## 1. Get the code and start the server

```bash
git clone https://github.com/MasonD15/ota-vla-lab.git
cd ota-vla-lab
python3 server.py
```

You should see the server announce itself on port **8321**. Leave it running.

## 2. Open the sim

```
http://127.0.0.1:8321/sim.html
```

A dark 3-D arena with coloured blocks. Bottom-left is the rover; the small panel
on the right labelled **rover camera (sent to LLM)** is the only view the model
ever gets.

## 3. Paste your API key

With no key configured, a **Start here** panel appears over the page on first
load. Paste your key, press **Save key & start**, and you are done — skip to
step 5.

If you dismissed it, open **🔑 Settings — API key** in the left panel, paste the
key, press **Save key**. The line underneath should turn green: `key set ✓`.

**Where to get a key:** <https://platform.openai.com/api-keys> → *Create new
secret key*. It looks like `sk-proj-...`. New accounts usually need a small
prepaid balance before the API will answer (OpenAI's minimum top-up is a few
dollars, and this sim spends cents — see step 6).

The key is written to `config.json` in the repo folder, which is gitignored and
never leaves your machine. The server sends it to `api.openai.com` and nowhere
else. You can also skip the UI entirely and export `OPENAI_API_KEY` before
launching the server.

## 4. (Optional) pick your hunt

The default goal is already a hunt: find the number painted on one face of one
block. Three buttons worth knowing:

- **🎯 Hunt one** — one block carries a number; the brief names its colour.
- **🔢 Survey all** — the rover must check every block and report what each one
  carries. Some of them carry nothing, and **the brief never says so** — not how
  many have numbers, not even that a blank block is possible. Discovering that,
  and being willing to report "none", is the whole test. Only a fully correct
  report is accepted; a wrong one is rejected and the run continues.
- **🎲 Randomize target** — re-rolls in place, under whichever mode is active.

Every session randomises the block positions, which of a block's four faces
carries its number, and the number itself. None of that appears in the prompt, so
the only route to the answer is to drive, look and reason.

And three worlds in the map dropdown:

| map | what it tests |
|---|---|
| `test arena (open, checkerboard)` | the baseline. **Start here** — this is the one that has been won end-to-end. |
| `house floor (rooms + furniture)` | walls that cast real vision shadows, doorways, furniture traps. The current frontier. |
| `house — AMBIGUOUS (every block is blue)` | the rover must discover that "the blue block" is six blocks and verify candidates itself. |

Two dropdowns set how the rover thinks:

- **thinker model** — defaults to `gpt-5.6-luna`. The 2026-09 models are still
  there, marked `legacy`; model choice is a capability cliff, not a dial
  (`gpt-4o-mini` hallucinated digits 10 times out of 10 in our benchmarks).
- **prompt** — `bare` (default) tells the rover what its body is, what its
  instruments mean and what each action does, and nothing else. `full` is the
  2026-09 scaffolding: search discipline, orbit recipe, contact-escape, and the
  code-written situation mirrors. Keep it to compare against.

To run the two arms against each other on identical worlds:

```bash
python3 tools/ab_runner.py --seeds 1,2,3 --arms bare,full --model gpt-5.6-luna
```

`?seed=N` makes a world reproducible — same layout, same target, same face, same
number — so a difference between arms is the prompt and not the draw.

## 5. Press ▶ Start autopilot

Then watch. What a healthy first minute looks like:

| when | what you should see |
|---|---|
| 0–3 s | one **planner** call turns your goal into numbered steps with machine-checkable conditions |
| 3–8 s | first **thinker** reply lands — the right-hand panel fills with 👁 observe / 🤔 assess / ➜ decide in the model's own words |
| ~10 s | it names what it can see and the blocks become **landmarks** on the map |
| 15–40 s | it faces the target and advances; the occupancy map behind it fills in from never-seen to seen-free |
| 40 s+ | it plots waypoint arcs to get behind the block, and code either flies them or rejects them against its own map |
| when it can read the digit | it answers — and you find out whether it was right |

Useful toggles in the HUD: **📜 logs** for every call with full JSON (click a row),
and **🤖 ai view** for the exact machine-readable map the model is handed.

## 6. What it costs

Measured, not estimated:

- **$0.0003–0.0005 per thought** with gpt-4.1
- **$0.023 for the whole winning run** (114 seconds, 26 thinks)
- **$0.05–0.15 for a 10-minute session**

A live token and dollar meter runs at the bottom of the log panel, so you never
have to guess. Nothing bills to this project — it is your key, your account.

---

## If something goes wrong

| symptom | fix |
|---|---|
| `Address already in use` | an old server is still up: `lsof -ti:8321 \| xargs kill` |
| Page loads but the rover never moves | check the key line reads `key set ✓`, then watch 📜 logs for a red error row |
| `No OpenAI API key` in the log | the key did not save — re-paste it in 🔑 Settings (no quotes, no trailing space) |
| `401` / `invalid_api_key` | the key was revoked or truncated; make a fresh one |
| `insufficient_quota` | the key is valid but the account has no credit balance |
| `model ... does not exist` | your account lacks access to that model; switch the thinker dropdown to `gpt-4.1-mini` |
| Title bar shows a JS error | a load-time crash — please open an issue with that title text |
| Thoughts look duplicated or confused | you have the sim open in two tabs. A red banner warns about this; keep one tab. |

## Where to go next

- [`README.md`](README.md) — what the system is and how the four layers fit together
- [`NOTABLE_MOMENTS.md`](NOTABLE_MOMENTS.md) — the two runs worth preserving, with raw logs
- [`LAB_NOTES.md`](LAB_NOTES.md) — the full engineering journal: every feature, every failure, every measured number, in order
