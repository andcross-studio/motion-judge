# motion-judge

![motion-judge finds vertical jank in screen recordings. Written in the Blood programming language. Four frames of a page scrolling: in the middle two, the bar is blank for 50 ms.](art/motion-judge.png)

Reads every frame of a screen recording and says where an animation or a drag is janky, and when. It is plain code, with
no AI model: the same video gives the same answer every time.

If you also give it the finger's path, it says whether the screen did what the finger asked.

It works on a recording from anything: iOS, Android, web or desktop. It judges **vertical** movement only (see
[Limits](#limits)).

![Four frames of a scrolling page. In the second and third the dark bottom bar is blank, outlined in red.](examples/flash.png)

A page scrolls, and its bottom bar goes blank for three frames: 50 ms, easy to feel and hard to see. The tool says:

```
FINDINGS flash.mp4: 77 frames, 59 moving, 1 finding(s)
      750 ms  flash     y 620-668  50 ms
```

It also draws the picture above, with the frames around each finding. (Cropped here: this is the lower half.)

## Quick start

You need [ffmpeg](https://ffmpeg.org) on the `PATH`. Download `motion-judge` for Linux x86-64 or macOS on Apple silicon from the
[releases](https://github.com/andcross-studio/motion-judge/releases); `SHA256SUMS.txt` there has the checksums. Then:

```sh
tar xzf motion-judge-*.tar.gz motion-judge              # one file: put it where you like
./motion-judge --examples clips                         # draws short clips, most with a planted fault
./motion-judge clips/flash.mp4
./motion-judge clips/drag.mp4 --touch clips/drag.touch.json
```

Then give it your own recording. You can name several videos at once, but only one with `--touch`.

Beside each video it writes:

- `VIDEO.motion.json`: the findings
- `VIDEO.motion.png`: the frames around up to eight findings, when there are any from the first table below
- `VIDEO.finger.png`: the drag in ten pictures, with `--touch`

## What it finds

From the video alone:

| Finding | Means |
|---|---|
| `flash` | something standing still changed and changed back within 130 ms |
| `jump` | a pane moved far more in one frame than in the frames around it |
| `backtrack` | it moved against its own direction for a frame or two |
| `pop` | a large part was replaced in one frame in the middle of a movement |
| `freeze` | it stood still for 80 ms or more in the middle of a movement |

A page that rests, is somewhere else in the next picture and stays there for 1.5 s is a `jump` too, up to 400 pt away.

A `jump` or `backtrack` in only a part of the screen also says how many other bands moved on normally.

With `--touch`:

| Finding | Means |
|---|---|
| `wrong-way` | the finger went one way, the screen the other |
| `unmoved` | the finger dragged 24 pt or more in 300 ms and nothing moved |
| `slow` | a tap was answered only after more than 700 ms |
| `ignored` | a tap changed nothing before the next one, or the end |
| `late` | the screen follows more than 120 ms behind the finger (needs `exact`, below) |

Also with `--touch`, as a **note**: `sprang-back`. The panel went back more than 150 pt once the finger let go, or to where it
started. That can be meant, so a note is not a finding: the result and the exit code stay the same, and you decide.

```
FINDINGS drag.mp4: 89 frames, 87 moving, 1 finding(s)
     1200 ms  wrong-way the finger went -72 pt, the screen +120 pt
     1300 ms  note: sprang-back, the finger left it at 336 pt, it came to rest at 600 pt
```

The 150 pt rest on one real case, a panel that sprang back 200 pt. In recorded drags, panels that settled on a stop as meant went back
up to 146 pt.

It follows the 24 pt high strip under the finger, so it says nothing when that strip is plain or leaves the screen.

## The touch file

Any tool that knows where the finger or pointer was can write one:

```json
{
  "width": 402,
  "began_ms": 1200,
  "samples": [
    {"ms": 0,   "x": 200, "y": 600},
    {"ms": 450, "x": 200, "y": 450},
    {"ms": 900, "x": 200, "y": 300}
  ]
}
```

- `samples`: where the finger was, in order. `ms` counts from the start of the drag. Positions between samples are filled
  in along a straight line. One sample alone is a tap.
- `width`: the screen's width in the units of `x` and `y`: points on iOS, dp on Android, CSS pixels on the web. Pixels
  work too if all three are in pixels. The default is 375.
- `began_ms`: when the drag began, counted from the start of the video. For a drag it may be up to 1.5 s off, because the
  tool lines up the two clocks itself. For a tap it has to be close.
- `exact`: set it to `true` only if `began_ms` is exact. Then the tool also reports `late`.

Use one file for one drag.

## Recording a drag

On a phone, use its own screen recorder. On a desktop or for a web page, use any screen recorder, cropped to the window.
None of them records the finger's path, so either run without `--touch` or have your test script write the touch file.

[record_drag.py](record_drag.py) is an example for iOS simulators. It uses
[agent-device](https://github.com/callstack/agent-device) to make one drag, record it and write the touch file. Open your
app with agent-device first, then run this in the folder where you want the video:

```sh
# from y 600 to 300 in 0.9 s, then hold 0.3 s; x is 200; WIDTH is the screen's width in points
WIDTH=402 python3 record_drag.py agent-device drag.mp4 200 600 300:900:300
motion-judge drag.mp4 --touch drag.touch.json
```

## In a script

`--json` prints one JSON document instead of the lines:

```sh
motion-judge flash.mp4 --json
```

```json
{"schema": "motion-judge/1", "videos": [{"video": "flash.mp4", "result": "findings", "frames": 77, "seconds": 1.4, "moving_frames": 59, "cuts_ms": [], "events": [{"frame": 43, "ms": 750, "kind": "flash", "size": 0.99, "y": 620, "text": "50 ms", "bands": 2, "bottom": 668}]}]}
```

`result` is `clean`, `findings` or `unreadable`. With `--touch`, those findings are
in `finger`, and notes in `notes`: `{"ms": 1300, "kind": "sprang-back", "left_at": 336, "rest_at": 600, "text": "…"}`.

| Exit code | Means |
|---|---|
| 0 | clean |
| 1 | findings |
| 2 | a video or touch file could not be read, ffmpeg is missing, or the call was wrong |

## Watching simulators live

`--watch` judges the screens of running simulators while they are used, without recording. It is made for simulators that publish their
screen in a shared memory ring (`SFBR`, version 3) and needs Linux 5.16 or newer.

```sh
motion-judge --watch phone-1=/dev/shm/phone-1.ring phone-2=/dev/shm/phone-2.ring --out watched --off switched-off
motion-judge --watch --table watched
```

- It writes numbers only: findings, how much was judged, and every gap. No picture is kept.
- Such a simulator publishes every picture only while somebody waits for one, so watching costs it some work. While a file
  `switched-off/phone-1` exists, that phone is left alone.
- A gap is never judged across, and the summary always names it: pictures missed, pictures held back, rings that were gone, and the time
  the watcher itself was down. What the simulator holds back before it has noticed a new watcher is listed apart, as starting.
- `freeze` is left out, because a simulator's timing is not a phone's.
- The table leads with what counts on any machine: a part that jumps while the rest moves on, `flash` and `backtrack`. When the whole page
  leaps and the pictures around it came unevenly, it is listed last, as uneven pace: mostly a busy machine catching up. Much of it means
  that motion can't be judged there.

## How it works

Each frame is made grey and shrunk to 375 pt wide, and frames that repeat the one before are dropped. Each frame is cut
into bands 24 pt high. For each band the tool looks for the vertical shift that best explains it from the frame before,
and measures what no shift explains. The findings are rules over those tracks: a `jump`, for example, is one frame's shift
far larger than its neighbours', in at least four bands at once. With `--touch`, it finds the time shift at which the
finger and the screen agree best, then compares them 300 ms at a time.

ffmpeg decodes the video, shrinks it and makes it grey. Everything else is [Blood](https://blood-lang.org), with no other
dependency: [film.blood](src/film.blood) reads the pictures and when each was shown, [tracks.blood](src/tracks.blood) finds the
shifts, [judge.blood](src/judge.blood) and [follow.blood](src/follow.blood) hold the rules, and [draw.blood](src/draw.blood)
draws the pictures.

## Coming from the Python version

The command line, exit codes and files are the same. Reported times are one frame later: they used to be one frame too early.

## Building it

It builds with [Blood](https://blood-lang.org) 0.0.19, and on Linux also needs Clang 16 or newer. `./build.sh` makes
`out/motion-judge`.

## Speed

Whole runs, from the video file to the written pictures, on 2 cores of an AMD Ryzen 9 7940HS that was also doing other work:

| Recording | Python and OpenCV version | This program | ffmpeg decoding alone |
|---|---|---|---|
| 6.5 s, 660 × 1434, a panel dragged by a finger | 13.8 s | 0.36 s | 0.17 s |
| 87 s, 1124 × 2436, mostly standing still | 50 s | 16 s | 11 s |

The first row is the best of five runs, the second a single run on a busier machine. Most of the time left is ffmpeg's: when much
moves, the old version spent nearly all of its time looking for shifts, which is now the small part.

## Tests

- `motion-judge --selftest` plants each fault except `late` in a drawn page, checks that it is found, and that a smooth scroll and
  a good drag are not flagged. It repeats the faults with every fifth picture missing, as a busy recorder leaves them.
- `motion-judge --selftest expected` also judges the clips as video files and compares with [expected/](expected), the findings of the
  Python and OpenCV version this one replaced: the same kind of finding, in the same band, within one frame. CI runs it on Linux
  for every change, and on macOS only for a release. So a green check on a pull request says nothing about macOS: run it on a Mac before
  merging what could differ there.

## Limits

- **A finding is a lead, not a gate.** Look at the pictures before you act on one. The only count so far is small: 8
  findings in 148 s of ordinary use on a phone. Two were real, two were false (a sheet sliding past) and four are
  undecided (short pauses in a scroll, one pop). So between a quarter and three quarters were false alarms.
- **No finding is not proof.** A busy simulator records few frames, so check the frame count it prints. A panel squashed
  to a sliver moves smoothly and passes, so look at `VIDEO.finger.png` too.
- **A simulator's timing is not a phone's.** Believe `freeze` and dropped frames only on a real device.
- **Vertical movement only.** In our check, a planted jump in a sideways scroll was missed. `--touch` compares only the
  finger's `y`.
- **Made for phone-shaped recordings.** Every video is shrunk to 375 wide, so a wide desktop window loses detail. In our
  check, a planted jump in a 1280 × 720 page of small text was missed. Crop to the part that moves.
- It looks at brightness only, not colour, and ignores the top 44 pt (a phone's clock).
- Its numbers come from phone recordings of one app and from drawn pages. We have not measured it on Android, web or
  desktop recordings.

## See also

[jankscan](https://github.com/stas4000/jankscan) looks for repeated and skipped frames in rendered videos. It needs only
Python and ffmpeg, and has a published benchmark, so use it to check a video you are about to post. motion-judge is for recordings of
an app's screen: it tracks which part moved and which way, and can compare that with the finger.

## Licence

[CC0-1.0](LICENSE). Use it for anything, with or without credit.
