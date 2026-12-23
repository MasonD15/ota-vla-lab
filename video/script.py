"""
Narration + visual plan for the explainer video.

Every number spoken here is measured, and comes from README.md, LAB_NOTES.md,
NOTABLE_MOMENTS.md or replay_win.json. If you change a number in the repo,
change it here too.
"""

SEGMENTS = [
    dict(
        id="01_intro",
        visual=dict(kind="title",
                    title="OTA-VLA Lab",
                    subtitle="Teaching an over-the-air language model to act like a "
                              "vision-language-action model",
                    footer="github.com/MasonD15/ota-vla-lab"),
        text="Real vision language action models are neural networks trained end to end. "
             "Camera frames go in, motor commands come out. This project asks a different "
             "question. How far can you push an ordinary cloud language model, called over "
             "the internet a few seconds apart, toward that same job? The answer turned out "
             "to be surprisingly far, as long as you are willing to learn, from logged "
             "evidence, exactly where language ends and control code has to begin.",
    ),
    dict(
        id="02_ui",
        visual=dict(kind="shot", src="../docs/screenshot.png", zoom0=1.02, zoom1=1.18,
                    caption="The whole lab: a Python standard-library server and a Three.js scene."),
        text="This is the whole lab. A Python standard library server, a browser scene, and "
             "nothing to install. The rover sits in a four point eight meter arena. A number "
             "is painted on one face of one block, and the rover has to find that face and "
             "read the number out loud.",
    ),
    dict(
        id="03_eyes",
        visual=dict(kind="eyes"),
        text="Here is everything the model is handed. One camera frame from the rover's own "
             "eye. The occupancy map the rover built for itself, where walls cast real vision "
             "shadows. And a page of telemetry. There is no ground truth, and there is no list "
             "of objects anywhere in the prompt. So when you hear it say blue block, that name "
             "is its own.",
    ),
    dict(
        id="04_stack",
        visual=dict(kind="stack"),
        text="The work is split across four layers. A planner runs once, and turns your "
             "sentence into numbered steps, each carrying a condition that code can check. "
             "A thinker runs about three times every ten seconds. It looks, it writes down "
             "what it believes, and it calls exactly one action. Underneath, code executes "
             "the motion at sixty hertz and measures the progress. At the bottom sit physics "
             "and safety. Slew limited motors, a watchdog, collisions, and a pre flight check "
             "that validates every path against the rover's own map.",
    ),
    dict(
        id="05_run_intro",
        visual=dict(kind="replay", t0=0.0, t1=3.0, label="the setup"),
        text="What follows is a real run, replayed from its own log. Nothing is staged. The "
             "poses, the plotted paths, the rejections and the sentences are the ones recorded "
             "on the third of September. The secret is the number four, painted on the blue "
             "block, on the face turned away from the center of the arena.",
    ),
    dict(
        id="06_run_label",
        visual=dict(kind="replay", t0=3.0, t1=12.0, label="look and label"),
        text="It starts by looking. It names two blocks and drops them onto its map as "
             "landmarks, and the planner's first step closes itself, because code could check "
             "it. Then it turns to face the blue block and begins to advance.",
    ),
    dict(
        id="07_run_bump",
        visual=dict(kind="replay", t0=12.0, t1=22.0, label="contact"),
        text="Nine hundred millimeters later it touches the block, and the safety layer recoils "
             "it. Watch what it does with that. It reverses for clearance, and starts plotting "
             "an arc, because it knows the number is on the far face and it has to get behind.",
    ),
    dict(
        id="08_run_reject",
        visual=dict(kind="replay", t0=22.0, t1=46.0, label="code says no"),
        text="Now the hard part. It plots a path, and code refuses to start it, because the "
             "segment crosses geometry on the rover's own map. It widens the arc. Refused "
             "again. It pivots for room and tries once more. Across this run the pre flight "
             "check turned down eight paths, and not one of them ever became a collision.",
    ),
    dict(
        id="09_run_orbit",
        visual=dict(kind="replay", t0=46.0, t1=75.0, label="the orbit"),
        text="Then an arc takes. Watch the trail. Seven replies in a row are a single word, "
             "continue, while the path it drew carries it physically around the block. Before "
             "that action existed, the model re plotted from scratch every few seconds and "
             "never finished a curve. Giving it a way to say keep going was worth more than "
             "any amount of prompt wording.",
    ),
    dict(
        id="10_run_answer",
        visual=dict(kind="replay", t0=75.0, t1=111.0, label="the far face"),
        text="Four more rejections near the end, one last arc, and the far face finally comes "
             "into view. The success check it had written for itself was that the number on "
             "the blue block is clearly visible. It reads the digit. Four. The answer is four. "
             "One hundred and fourteen seconds, twenty six thinks, two point three cents.",
    ),
    dict(
        id="11_lesson_split",
        visual=dict(kind="points", title="What six days of failure taught us", points=[
            ("Language models do semantics and choice",
             "Naming things, deciding what matters, choosing what to do next."),
            ("Code does geometry, measurement and safety",
             "Every rule that lived only in prose was eventually ignored, confirmed about six separate times."),
            ("Capability arrives when code measures progress",
             "Not when the prompt is rewritten more firmly."),
        ]),
        text="Six days of failures produced that run, and they all pointed the same direction. "
             "Language models do semantics and choice. Code does geometry, execution, "
             "measurement and safety. Every rule that lived only in prose was eventually "
             "ignored, and we confirmed that about six separate times. Every capability became "
             "reliable the moment code measured its progress.",
    ),
    dict(
        id="12_lesson_horizon",
        visual=dict(kind="slide", title="Long horizon, or missing variable?", rows=[
            ("Orbiting a block, before swept angle was a number", "impossible"),
            ("After swept angle became a number it could see", "+ routine"),
            ("Consecutive continue calls in the winning orbit", "7"),
        ], note="A long-horizon problem is very often just a missing progress variable."),
        text="The second lesson is about long horizon tasks. Orbiting a block was impossible "
             "until swept angle became a number the rover could actually see. After that it "
             "was routine. A long horizon problem is very often just a missing progress "
             "variable wearing a disguise.",
    ),
    dict(
        id="13_lesson_model",
        visual=dict(kind="slide", title="Model choice is a cliff, not a dial", rows=[
            ("gpt-4o-mini, reading the digit", "0 / 10  FAIL"),
            ("gpt-4.1-mini, reading the digit", "perfect"),
            ("gpt-4.1-mini, plotting a path", "never"),
            ("gpt-4.1, plotting a path", "+ first try"),
        ], note="Same prompt, same scaffolding, same arena. Only the model changed."),
        text="The third lesson is about model choice. It is a cliff, not a dial. In our "
             "benchmarks, gpt four o mini hallucinated the digit ten times out of ten. gpt "
             "four point one mini read the digits perfectly, but never once plotted a path. "
             "gpt four point one drew good arcs on its first attempt. Same prompt, same "
             "scaffolding, same arena.",
    ),
    dict(
        id="14_outro",
        visual=dict(kind="outro"),
        text="The open arena has been won. The house floor, with real vision shadows and "
             "furniture to get wedged on, has not. All of it is in the repository, including "
             "every failure in the lab notes, which is the part worth reading. Clone it, paste "
             "your own key, and press start.",
    ),
]
