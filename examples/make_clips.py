# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["opencv-python-headless==4.10.0.84", "numpy==1.26.4"]
# ///
# SPDX-License-Identifier: CC0-1.0
"""make_clips.py: draws two short screen recordings with a planted fault each, to try motion_judge.py on.

flash.mp4                    a page scrolls; its bottom bar goes blank for three frames
drag.mp4, drag.touch.json    a finger drags the page up; near the end the page springs back down while the finger still goes up
"""
import json
import cv2, numpy as np
W, H = 375, 812
# John 1:1-3, Berean Standard Bible (public domain)
WORDS = ("In the beginning was the Word and the Word was with God and the Word was God He was with God in the beginning "
         "Through Him all things were made and without Him nothing was made that has been made").split()

def text_page():
    page = np.full((3000, W), 250, np.uint8); k = 0
    for y in range(20, 2980, 30):
        x = 16
        while x < W - 90:
            word = WORDS[k % len(WORDS)]; k += 1
            cv2.putText(page, word, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, 20, 1, cv2.LINE_AA)
            x += cv2.getTextSize(word, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)[0][0] + 9
    return page

def write(name, frames):
    video = cv2.VideoWriter(name, cv2.VideoWriter_fourcc(*"mp4v"), 60, (W, H))
    for f in frames: video.write(cv2.cvtColor(f, cv2.COLOR_GRAY2BGR))
    video.release(); print("wrote", name)

page = text_page()

frames, y = [], 300.0
for t in range(90):
    y += 9 * np.exp(-((t - 40) / 22) ** 2); f = page[int(y):int(y) + H].copy()
    f[600:680] = 20; cv2.putText(f, "Read  Search  Notes", (20, 645), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 240, 2)
    if 45 <= t < 48: f[600:680] = 235
    frames.append(f)
write("flash.mp4", frames)

# the finger goes up 4 pt a frame for 90 frames, starting 12 frames in
offset = [4 * t if t < 66 else max(0, 264 - 12 * (t - 66)) for t in range(90)]
offset = [0] * 12 + offset + [offset[-1]] * 12
write("drag.mp4", [page[1000 + o:1000 + o + H] for o in offset])
samples = [{"ms": round(t * 1000 / 60), "x": 180, "y": 600 - 4 * t} for t in range(90)]
with open("drag.touch.json", "w") as f: json.dump({"width": W, "began_ms": 200, "samples": samples}, f)
print("wrote drag.touch.json")
