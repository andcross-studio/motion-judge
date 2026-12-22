#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""record_drag.py AGENT_DEVICE OUT.mp4 X Y0 Y1[:ms[:hold]] [Y2…]: one finger, one recording, on an iOS simulator.

An example for agent-device (https://github.com/callstack/agent-device), with the app already open in it. For anything else, record
the screen your own way and write the touch file yourself (README).

Down at (X, Y0), through each height in turn (ms to get there, then held), then up. Writes OUT.mp4 and OUT.touch.json, where the
finger was, for `motion_judge.py OUT.mp4 --touch OUT.touch.json`. AGENT_DEVICE is the agent-device command; X and Y are in points.
Set WIDTH to the screen's width in points (default 440)."""
import json, subprocess, sys, time
if len(sys.argv) < 6: sys.exit(__doc__)
D, out, x, y0, *legs = sys.argv[1:]; x, y = float(x), float(y0); s = [{"offsetMs": 0, "point": {"x": x, "y": y}}]; t = 0
for leg in legs:
    a = [float(v) for v in leg.split(":")]; y1, ms, hold = a[0], a[1] if len(a) > 1 else 800, a[2] if len(a) > 2 else 0; n = max(2, round(ms / 40))
    for k in range(1, n + 1): s.append({"offsetMs": round(t + ms * k / n), "point": {"x": x, "y": round(y + (y1 - y) * k / n, 1)}})
    t += ms; y = y1
    if hold: t += hold; s.append({"offsetMs": round(t), "point": {"x": x, "y": y}})
def run(*a):
    p = subprocess.run([D, *a], capture_output=True, text=True); r = (p.stdout + p.stderr).strip()
    if p.returncode: print("FAILED", a[:2], r[-300:])
    return r
print(run("record", "start", "--scope", "device", out).splitlines()[-1][:120]); r0 = time.time(); time.sleep(0.6); g0 = time.time()
print(run("gesture", "path", json.dumps({"durationMs": s[-1]["offsetMs"], "samples": s[:256]}))[-160:]); g1 = time.time(); time.sleep(1.2)
print(run("record", "stop").splitlines()[-1][:160])
json.dump({"began_ms": round((g1 - r0) * 1000 - s[-1]["offsetMs"]), "call_ms": round((g1 - g0) * 1000), "samples": [{"ms": p["offsetMs"], "x": p["point"]["x"], "y": p["point"]["y"]} for p in s], "width": int(__import__("os").environ.get("WIDTH", "440"))}, open(out.replace(".mp4", ".touch.json"), "w"))
