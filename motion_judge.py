# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["opencv-python-headless==4.10.0.84", "numpy==1.26.4"]
# ///
# SPDX-License-Identifier: CC0-1.0
"""motion_judge.py VIDEO… [--touch FILE]: is this motion smooth? Reads every frame of a screen recording; no AI model.

Each frame is cut into bands 24 pt high. For each band and frame it finds how far the band moved (its best vertical shift) and
how much changed that no movement explains. From those tracks:
  flash      a band that is standing still changes and changes back within 130 ms
  jump       a band moves far more in one frame than in the frames around it
  backtrack  a band moves against its own direction for a frame or two, then goes on
  pop        a large part of the screen is replaced in a single frame, with no movement or fade
  freeze     the picture stands still for 80 ms or more in the middle of a movement (a simulator's or emulator's timing is not a real device's)
With --touch (one video; where the finger was: {"width": 402, "samples": [{"ms": 0, "x": 24, "y": 470}, …]}, ms on any clock that
starts near the recording's, "width" the screen's width in the same units as x and y), it also asks whether the screen did what the
finger asked:
  wrong-way  the finger drags one way and what moves goes the other
  unmoved    the finger drags 24 pt or more in 300 ms and nothing moves
  late       the screen follows more than 120 ms behind the finger (only with "began_ms" and "exact": true in the touch file)
  ignored    a tap changes nothing within 700 ms
Prints one line per event, writes VIDEO.motion.json, VIDEO.motion.png (four frames around each of the worst events) and,
with --touch, VIDEO.finger.png (the drag in ten pictures, a dot where the finger was).
--json prints one JSON document instead of the lines. Exit 0: clean; 1: findings; 2: a video or touch file could not be read, or
the call was wrong. Findings are advice: some are false alarms (README).   motion_judge.py --selftest plants known faults and checks each is found."""
import json, sys
from pathlib import Path
import cv2, numpy as np
W = 375; BAND = 24; REACH = 72        # the working width in points; a band's height; the furthest shift looked for in one frame
MOVE, STILL = 1.5, 0.6                # pt per frame: moving; standing still

def read(path):
    """The distinct pictures of a recording, when each was shown (ms), and when it ends: recordings space their frames unevenly."""
    c = cv2.VideoCapture(str(path)); g, at, when = [], [], 0.0
    while True:
        when = c.get(cv2.CAP_PROP_POS_MSEC); ok, f = c.read()
        if not ok: break
        h = round(f.shape[0] * W / f.shape[1]); x = cv2.cvtColor(cv2.resize(f, (W, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if g and (cv2.absdiff(g[-1][44:], x[44:]) > 12).mean() < 0.0004: continue
        g.append(x); at.append(when)
    return np.array(g), np.array(at), when

def tracks(g, top=44):
    """(shift, unexplained, raw change) per band and step: shift nan where the band is too plain to tell."""
    n, h, w = g.shape; ys = list(range(top, h - BAND, BAND)); sh = np.full((n, len(ys)), np.nan); un = np.zeros((n, len(ys))); raw = np.zeros((n, len(ys)))
    for t in range(1, n):
        a, b = g[t - 1], g[t]; d = cv2.absdiff(a, b)
        if d.max() < 6: sh[t] = 0; continue
        for i, y in enumerate(ys):
            band = b[y:y + BAND]; raw[t, i] = (d[y:y + BAND] > 24).mean()
            if raw[t, i] < 0.002: sh[t, i] = 0 if band.std() >= 6 else np.nan; continue     # a blank band says nothing about movement
            if band.std() < 6: continue                                                       # turned blank: something slid over it
            y0, y1 = max(0, y - REACH), min(h, y + BAND + REACH)
            m = cv2.matchTemplate(a[y0:y1], band, cv2.TM_SQDIFF)[:, 0] / band.size
            k = int(m.argmin()); still = m[y - y0]
            if m[k] > 0.6 * still: k = y - y0      # no shift clearly better than none
            else:                                  # lines of text look alike: a second place as good means we can't tell
                far = np.concatenate([m[:max(0, k - 5)], m[k + 6:]])
                if len(far) and far.min() < 1.6 * m[k] + 2: un[t, i] = 0; continue
            s = y - (y0 + k); src = a[y0 + k:y0 + k + BAND]
            un[t, i] = (cv2.absdiff(src, band) > 40).mean(); sh[t, i] = s if un[t, i] < 0.06 else np.nan
    return sh, un, raw, ys

def judge(g, at, top=44):
    sh, un, raw, ys = tracks(g, top); n = len(g); ev = []; at = np.asarray(at, float); dt = np.maximum(np.diff(at, prepend=at[0] - 16.7), 8.0); ms = 16.7
    sh = sh / (dt[:, None] / 16.7)          # points per 60th of a second, whatever the recording's spacing
    def add(t, kind, size, y, text): ev.append({"frame": int(t), "ms": round(at[t]), "kind": kind, "size": round(float(size), 2), "y": int(y), "text": text})
    # the page's own speed at each step: the median shift of its moving bands
    speed = np.array([np.nanmedian(r[np.abs(r) >= MOVE]) if (np.abs(np.nan_to_num(r)) >= MOVE).sum() >= 2 else 0 for r in sh])
    for i, y in enumerate(ys):
        t = 1
        while t < n - 1:
            if raw[t, i] > 0.12:
                before = g[t - 1][y:y + BAND]
                for k in range(1, 9):
                    if t + k >= n or at[t + k] - at[t] > 130: break
                    after = g[t + k][y:y + BAND]
                    if (cv2.absdiff(before, after) > 24).mean() < 0.02:
                        around = np.nan_to_num(sh[max(1, t - 3):t + k + 4, i]); quiet = raw[max(1, t - 4):t, i].max(initial=0) < 0.02 and raw[t + k + 1:t + k + 5, i].max(initial=0) < 0.02
                        if quiet: add(t, "flash", raw[t, i], y, f"{at[t + k] - at[t]:.0f} ms"); t += k
                        break
            t += 1
        s = sh[:, i]
        for t in range(3, n - 3):
            if np.isnan(s[t]): continue
            near = np.concatenate([s[t - 3:t], s[t + 1:t + 4]]); near = near[~np.isnan(near)]
            if len(near) < 5: continue
            usual = np.median(near)
            if abs(s[t]) > 12 and abs(s[t] - usual) > 10 and abs(s[t]) > 3 * max(np.abs(near).max(), 1): add(t, "jump", abs(s[t]), y, f"{s[t]:+.0f} pt a frame; {usual:+.0f} around it")
            elif abs(s[t]) >= 2 and abs(usual) >= MOVE and np.sign(s[t]) != np.sign(usual) and (np.sign(near[np.abs(near) >= MOVE]) == np.sign(usual)).mean() > 0.8: add(t, "backtrack", abs(s[t]), y, f"{s[t]:+.0f} pt against {usual:+.0f}")
    cuts = []
    for t in range(1, n):
        lost = (un[t] > 0.15).mean()
        if lost > 0.22:
            fade = max((un[x] > 0.05).mean() for x in (max(1, t - 1), min(n - 1, t + 1)))
            if fade >= lost * 0.5: continue
            y = ys[int(np.argmax(un[t]))]; near = np.abs(speed[max(1, t - 5):t + 6]) >= MOVE
            # a tab or a page changed at once is a cut, and meant; in the middle of a movement it is a pop
            if near.sum() >= 3: add(t, "pop", lost, y, f"{lost:.0%} of the screen replaced in one frame, mid-movement")
            else: cuts.append(round(at[t]))
    for t in range(4, n - 3):
        gap = dt[t]
        if gap < 80: continue
        a, b = speed[t - 3:t], speed[t:t + 3]
        if (np.abs(a) >= MOVE).sum() >= 2 and (np.abs(b) >= MOVE).sum() >= 1 and np.sign(np.sum(a)) == np.sign(np.sum(b)): add(t, "freeze", gap, 0, f"{gap:.0f} ms still in the middle of a movement")
    # one event per fault: bands that report the same kind within 3 frames are one
    out = []
    for e in sorted(ev, key=lambda e: (e["kind"], e["frame"], e["y"])):
        p = next((o for o in out if o["kind"] == e["kind"] and abs(o["frame"] - e["frame"]) <= 3), None)
        if p: p["bands"] += 1; p["bottom"] = max(p["bottom"], e["y"] + BAND); p["y"] = min(p["y"], e["y"]); p["size"] = max(p["size"], e["size"])
        else: out.append({**e, "bands": 1, "bottom": e["y"] + BAND})
    need = {"pop": 1, "freeze": 1, "flash": 2}     # a real jump carries the whole pane: several bands agree
    out = [o for o in out if o["bands"] >= need.get(o["kind"], 4)]
    moving = int((np.abs(speed) >= MOVE).sum())
    return {"frames": n, "seconds": round((at[-1] - at[0]) / 1000, 1), "moving_frames": moving, "cuts_ms": cuts, "events": sorted(out, key=lambda o: o["frame"]), "smooth": not out}

def follow(g, at, touch, top=44, end=None):
    """What the screen did against what the finger did. The clocks are lined up first, by the shift (±1.5 s) at which they agree best."""
    sh, _, raw, _ = tracks(g, top); at = np.asarray(at, float); n = len(g)
    pts = sorted(touch["samples"], key=lambda p: p["ms"]); t0 = touch.get("began_ms", 0)
    fm = np.array([p["ms"] for p in pts], float) + t0; fy = np.array([p["y"] for p in pts], float); fx = np.array([p["x"] for p in pts], float)
    moved = np.array([np.nanmedian(x[np.abs(x) >= 0.5]) if (np.abs(np.nan_to_num(x)) >= 0.5).sum() >= 2 else 0.0 for x in sh])
    ev = []; span = fm[-1] - fm[0]; travel = np.abs(np.diff(fy)).sum() + np.abs(np.diff(fx)).sum()
    if travel < 10:                      # taps
        for m, y in zip(fm, fy):
            w = [t for t in range(1, n) if m - 100 <= at[t] <= m + 700]
            if not any((raw[t] > 0.01).any() for t in w): ev.append({"ms": round(m), "kind": "ignored", "text": f"a tap at y {y:.0f} changed nothing in 700 ms"})
        return ev, 0
    grid = np.arange(at[0], max(at[-1], end or 0, fm[-1]), 1000 / 60); path = np.cumsum(moved * np.diff(at, prepend=at[0] - 16.7) / 16.7); screen = path[np.maximum(np.searchsorted(at, grid, side="right") - 1, 0)]     # a picture stays until the next
    def finger(shift): return np.interp(grid - shift, fm, fy)
    smooth = lambda v: np.convolve(np.abs(np.diff(v)), np.ones(7) / 7, "same")
    def agree(shift): return -float(np.sum((smooth(finger(shift)) - smooth(screen)) ** 2))      # a bar keeps the finger's own speed
    shifts = np.arange(-1500, 1501, 1000 / 60); best = float(shifts[int(np.argmax([agree(x) for x in shifts]))]) if np.abs(np.diff(screen)).sum() > 5 else 0.0
    f = finger(best); step = 18          # 300 ms
    for k in range(0, len(grid) - step, step // 2):
        df, ds = f[k + step] - f[k], screen[k + step] - screen[k]; when = round(grid[k])
        if abs(df) < 24: continue
        if abs(ds) < 2: kind, text = "unmoved", f"the finger went {df:+.0f} pt in 300 ms and nothing moved"
        elif np.sign(df) != np.sign(ds) and abs(ds) > 6: kind, text = "wrong-way", f"the finger went {df:+.0f} pt, the screen {ds:+.0f} pt"
        else: continue
        if ev and ev[-1]["kind"] == kind and when - ev[-1]["to_ms"] <= 200: ev[-1]["to_ms"] = when + 300; ev[-1]["parts"] += 1
        else: ev.append({"ms": when, "to_ms": when + 300, "kind": kind, "text": text, "parts": 1})
    lag = best if "began_ms" in touch and touch.get("exact") else 0
    if lag > 120: ev.append({"ms": round(fm[0]), "kind": "late", "text": f"the screen follows {lag:.0f} ms behind the finger"})
    return ev, best

def finger_strip(g, at, touch, shift, path, shots=10):
    """The drag in ten pictures, a dot where the finger was."""
    pts = touch["samples"]; fm = np.array([p["ms"] for p in pts], float) + touch.get("began_ms", 0) + shift; out = []
    for m in np.linspace(fm[0], fm[-1] + 250, shots):
        t = int(np.argmin(np.abs(np.asarray(at) - m))); x = cv2.cvtColor(g[t], cv2.COLOR_GRAY2BGR)
        if fm[0] <= m <= fm[-1]:
            c = (int(np.interp(m, fm, [p["x"] for p in pts]) * W / touch.get("width", W)), int(np.interp(m, fm, [p["y"] for p in pts]) * W / touch.get("width", W)))
            cv2.circle(x, c, 15, (0, 140, 255), 3); cv2.circle(x, c, 4, (0, 140, 255), -1)
        cv2.putText(x, f"{m - fm[0]:.0f} ms", (W // 2 - 40, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 2); out.append(np.pad(x, ((0, 0), (0, 6), (0, 0))))
    half = (len(out) + 1) // 2; out += [np.zeros_like(out[0])] * (2 * half - len(out)); cv2.imwrite(str(path), np.vstack([np.hstack(out[:half]), np.hstack(out[half:])]))

def strip(g, r, path):
    rows = []
    for e in sorted(r["events"], key=lambda e: -e["bands"])[:8]:
        f = [cv2.cvtColor(g[min(max(e["frame"] + d, 0), len(g) - 1)], cv2.COLOR_GRAY2BGR) for d in (-1, 0, 1, 3)]
        for x in f: cv2.rectangle(x, (1, max(e["y"], 1)), (W - 2, min(e["bottom"], x.shape[0] - 2)), (0, 0, 255), 2)
        row = np.hstack(f); cv2.putText(row, f"{e['kind']} {e['ms']} ms", (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2); rows.append(row)
    if rows: cv2.imwrite(str(path), np.vstack(rows))

def selftest():
    rng = np.random.default_rng(1); page = np.full((3000, W), 250, np.uint8)
    for y in range(20, 2980, 26):
        x = 16
        while x < W - 60: w = int(rng.integers(18, 60)); cv2.putText(page, "".join(rng.choice(list("abdeghkmnopqrstuw"), w // 9)), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 20, 1, cv2.LINE_AA); x += w + 10
    def film(fault=None, at=45, n=90, h=812):
        f = []; y = 300.0; ease = lambda t: 9 * np.exp(-((t - 40) / 22.0) ** 2)
        for t in range(n):
            v = ease(t)
            if fault == "jump" and t == at: v += 40
            if fault == "backtrack" and t == at: v = -7
            if fault == "freeze" and at <= t < at + 7: v = 0
            y += v; p = page[int(round(y)):int(round(y)) + h].copy(); p[600:680] = 20; cv2.putText(p, "Study  Word  Notes", (20, 645), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 240, 2)
            if fault == "flash" and at <= t < at + 3: p[600:680] = 235
            if fault == "pop" and t >= at: p[44:420] = np.roll(page[1500:1876], 7, 1)
            f.append(cv2.GaussianBlur(p, (3, 3), 0.5))
        return np.array(f)
    bad = 0
    for fault, uneven in [(f, u) for u in (False, True) for f in (None, "flash", "jump", "backtrack", "freeze", "pop")]:
        f = film(fault); keep = [0] + [t for t in range(1, len(f)) if cv2.absdiff(f[t], f[t - 1]).max() > 12]; at = np.arange(len(f)) * 1000 / 60
        if uneven: keep = [t for t in keep if t % 5 != 2 or abs(t - 45) < 6]    # a recorder that skips every fifth picture
        r = judge(f[keep], at[keep]); kinds = {e["kind"] for e in r["events"]}; near = all(abs(e["ms"] - 750) <= 140 for e in r["events"])
        ok = (kinds == set()) if fault is None else (fault in kinds and near); bad += not ok
        print("ok  " if ok else "BAD ", ("uneven " if uneven else "") + (fault or "smooth"), "->", [(e["kind"], e["ms"], e["bands"], e["text"]) for e in r["events"]])
    # a drag: the page follows the finger, goes against it, or stays put
    finger = [{"ms": round(t * 1000 / 60), "x": 180, "y": 600 - 5 * t} for t in range(60)]
    for name, sign in (("follows", 1), ("wrong-way", -1), ("unmoved", 0)):
        f = [page[1200:2012].copy()] * 12 + [page[1200 + sign * 5 * t:2012 + sign * 5 * t].copy() for t in range(60)]
        if not sign: f = [np.roll(x, 0) for x in f]; f[-1] = page[1230:2042].copy()
        keep = [0] + [t for t in range(1, len(f)) if cv2.absdiff(f[t], f[t - 1]).max() > 12]; ev, _ = follow(np.array([f[t] for t in keep]), np.array(keep) * 1000 / 60, {"samples": finger, "began_ms": 200})
        kinds = {e["kind"] for e in ev}; ok = kinds == (set() if name == "follows" else {name}); bad += not ok
        print("ok  " if ok else "BAD ", "finger:", name, "->", [(e["kind"], e["ms"], e["text"]) for e in ev])
    ev, _ = follow(np.array([page[:812], page[30:842]]), np.array([0, 2000]), {"samples": [{"ms": 500, "x": 50, "y": 300}]}); ok = [e["kind"] for e in ev] == ["ignored"]; bad += not ok
    print("ok  " if ok else "BAD ", "finger: ignored tap ->", [e["text"] for e in ev])
    import contextlib, io, tempfile
    with tempfile.TemporaryDirectory() as d:
        def write(name, frames):
            w = cv2.VideoWriter(f"{d}/{name}", cv2.VideoWriter_fourcc(*"mp4v"), 60, (W, 812))
            for x in frames: w.write(cv2.cvtColor(x, cv2.COLOR_GRAY2BGR))
            w.release(); return f"{d}/{name}"
        still = write("still.mp4", [page[1200:2012]] * 90); smooth = write("smooth.mp4", film()); flash = write("flash.mp4", film("flash")); Path(f"{d}/bad.mp4").write_text("not a video")
        Path(f"{d}/t.json").write_text(json.dumps({"samples": finger, "began_ms": 100}))
        for name, want, args in (("clean", 0, [smooth]), ("findings", 1, [flash]), ("unreadable", 2, [f"{d}/bad.mp4"]), ("no video named", 2, []), ("a drag on a frozen screen", 1, [still, "--touch", f"{d}/t.json"])):
            o = io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()): got = main([*args, "--json"])
            ok = got == want and (not args or json.loads(o.getvalue())["schema"] == "motion-judge/1"); bad += not ok
            print("ok  " if ok else "BAD ", f"exit {got}: {name}")
    return bad

def report(v, touch):
    g, at, end = read(v); name = Path(v).name
    if not len(g): return {"video": name, "result": "unreadable"}
    r = judge(g, at) if len(g) >= 8 else {"frames": len(g), "seconds": round(end / 1000, 1), "moving_frames": 0, "cuts_ms": [], "events": [], "smooth": True}
    if touch:
        scale = W / touch.get("width", W); asked = {**touch, "samples": [{**p, "y": p["y"] * scale, "x": p["x"] * scale} for p in touch["samples"]], "width": W}
        r["finger"], shift = follow(g, at, asked, end=end); r["smooth"] &= not r["finger"]; finger_strip(g, at, asked, shift, v + ".finger.png")
    r = {"video": name, "result": "clean" if r.pop("smooth") else "findings", **r}
    Path(v + ".motion.json").write_text(json.dumps(r, indent=1)); strip(g, r, v + ".motion.png")
    return r

def main(args):
    touch, as_json = None, "--json" in args; args = [a for a in args if a != "--json"]
    if "--touch" in args: i = args.index("--touch"); touch = json.loads(Path(args[i + 1]).read_text()); del args[i:i + 2]
    if not args or any(a.startswith("-") for a in args) or (touch and len(args) != 1): print(__doc__, file=sys.stderr); return 2
    out = [report(v, touch) for v in args]
    if as_json: print(json.dumps({"schema": "motion-judge/1", "videos": out}))
    for r in [] if as_json else out:
        if r["result"] == "unreadable": print(f"CAN'T READ {r['video']}"); continue
        print(f"{r['result'].upper()} {r['video']}: {r['frames']} frames, {r['moving_frames']} moving, {len(r['events']) + len(r.get('finger', []))} finding(s)" + ("" if r["frames"] >= 8 else "; almost nothing moved, or the recorder caught too few frames"))
        for e in r["events"]: print(f"   {e['ms']:6d} ms  {e['kind']:9s} y {e['y']}-{e['bottom']}  {e['text']}")
        for e in r.get("finger", []): print(f"   {e['ms']:6d} ms  {e['kind']:9s} {e['text']}")
    return 2 if any(r["result"] == "unreadable" for r in out) else int(any(r["result"] == "findings" for r in out))

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: sys.exit(1 if selftest() else 0)
    try: sys.exit(main(sys.argv[1:]))
    except Exception as e: print(f"motion-judge: {type(e).__name__}: {e}", file=sys.stderr); sys.exit(2)
