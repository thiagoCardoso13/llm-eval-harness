"""Renders docs/demo.gif from the real output of `llmeval compare` on the recorded runs."""
import subprocess

from PIL import Image, ImageDraw, ImageFont

FONT = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 17)
W, H, PAD, LH = 1000, 560, 22, 24
BG, FG, DIM, OK, BAD, PROMPT = (22, 25, 30), (230, 232, 235), (150, 158, 168), (76, 194, 122), (255, 123, 114), (122, 162, 255)
M = "3.5-flash-lite"
STEPS = [(f"{M}/triage/v1", f"{M}/triage/v2"), (f"{M}/triage/v1", f"{M}/triage/v3"),
         (f"{M}/summaries/v1", f"{M}/summaries/v2")]


def run(a, b):
    p = subprocess.run(["llmeval", "compare", a, b], capture_output=True, text=True)
    lines = p.stdout.rstrip().splitlines()
    head, changes = lines[:5 if "critical" in p.stdout else 4], lines[4:]
    changes = [x for x in lines[len(head):]]
    if len(changes) > 4:
        changes = changes[:3] + [f"  ... and {len(changes) - 3} more changed cases"]
    return head + changes, p.returncode


def frame(done, typing=None, out=None, code=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = PAD
    for cmd, lines, rc in done:
        d.text((PAD, y), "$ ", font=FONT, fill=PROMPT)
        d.text((PAD + 24, y), cmd, font=FONT, fill=FG)
        y += LH
        for ln in lines:
            col = BAD if ("REGRESSION" in ln or "critical" in ln) else OK if "NO SIGNIFICANT" in ln else FG
            d.text((PAD, y), ln[:104], font=FONT, fill=col)
            y += LH
        d.text((PAD, y), f"exit code {rc}", font=FONT, fill=BAD if rc else OK)
        y += LH * 1.6
    if typing is not None:
        d.text((PAD, y), "$ ", font=FONT, fill=PROMPT)
        d.text((PAD + 24, y), typing + "▌", font=FONT, fill=FG)
    return img


frames, durs, done = [], [], []
for a, b in STEPS:
    cmd = f"llmeval compare {a} {b}"
    done = done[-1:] if len(done) > 1 else done   # keep the screen readable
    for i in range(0, len(cmd) + 1, 4):
        frames.append(frame(done, cmd[:i]))
        durs.append(60)
    lines, rc = run(a, b)
    done = done + [(cmd, lines, rc)]
    frames.append(frame(done))
    durs.append(3200)
frames[0].save("docs/demo.gif", save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
print(len(frames), "frames")
