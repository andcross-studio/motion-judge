# motion-judge

![motion-judge finds jank in recordings and changes in pictures. Written in the Blood programming language. Left: a bar that goes blank for 50 ms in a recording. Right: a word that is missing between two pictures of a page.](art/motion-judge.png)

Two checks for what an app or a page looks like:

- **`motion-judge film.mp4`** reads every frame of a screen recording and says where an animation or a drag is janky, and when. Give it
  the finger's path too, and it says whether the screen did what the finger asked.
- **`motion-judge compare first.png second.png`** compares two pictures of the same page and says what moved, changed or is missing, by
  how much, and what the differences share.

Written in [Blood](https://blood-lang.org). It is plain code, with no AI model: the same input gives the same answer every time.

It works on recordings and pictures from anything: iOS, Android, web or desktop. In recordings it judges **vertical** movement only (see
[What it can't tell](#what-it-cant-tell)).

## A flash in a recording

![Four frames of a scrolling page. In the second and third the dark bottom bar is blank, outlined in red.](examples/flash.png)

A page scrolls, and its bottom bar goes blank for three frames: 50 ms, easy to feel and hard to see. The tool says:

```
FINDINGS flash.mp4: 77 frames, 59 moving, 1 finding(s)
      750 ms  flash     y 620-668  50 ms
```

It also draws the picture above, with the frames around each finding. (Cropped here: this is the lower half.)

## Two pictures of a page

![A page with three numbered boxes, and the second page beside it: a line in red and cyan, a red word, and a button in two colours.](examples/compare.png)

On the second page one line stands 2 pt further right, a word is missing and the button has another colour. The tool says:

```
3 difference(s), 2 of them high, 0 shared cause(s); 11 marks matched
  #1  medium moved line  first 60,335 316x37  second 66,335 316x37  dx +6 dy 0 dw 0 dh 0
  #2  high missing part of a line  first 465,515 116x37  second -
  #3  high colour box  first 60,780 1005x150  second 60,780 1005x150  #285ac8 -> #1e8c5a
```

It also draws the picture above. On the left the pages lie over each other: ink only the first has is red, ink only the second has is
cyan, and what agrees is grey (so a changed colour is murky there). On the right is the second page.

## Quick start

On a Mac with Apple silicon:

```sh
curl -fsSLO https://github.com/andcross-studio/motion-judge/releases/download/v2.2.0/motion-judge-macos-arm64.tar.gz
curl -fsSLO https://github.com/andcross-studio/motion-judge/releases/download/v2.2.0/SHA256SUMS.txt
grep macos-arm64 SHA256SUMS.txt | shasum -a 256 -c -                 # says OK
tar xzf motion-judge-macos-arm64.tar.gz motion-judge         # one file: put it where you like
```

On Linux x86-64:

```sh
curl -fsSLO https://github.com/andcross-studio/motion-judge/releases/download/v2.2.0/motion-judge-linux-x86_64.tar.gz
curl -fsSLO https://github.com/andcross-studio/motion-judge/releases/download/v2.2.0/SHA256SUMS.txt
grep linux-x86_64 SHA256SUMS.txt | sha256sum -c -                 # says OK
tar xzf motion-judge-linux-x86_64.tar.gz motion-judge         # one file: put it where you like
```

If you downloaded it in a browser, macOS may refuse to open it, as it isn't signed: `xattr -d com.apple.quarantine motion-judge`.

For recordings you also need [ffmpeg](https://ffmpeg.org) on the `PATH`; `compare` needs nothing else. `compare` and `record` are new in
2.2.0. Then:

```sh
./motion-judge --examples clips                         # draws short clips and two pages, with planted faults
./motion-judge clips/flash.mp4
./motion-judge clips/drag.mp4 --touch clips/drag.touch.json
./motion-judge compare clips/first.png clips/second.png --picture clips/compared.png
```

Then give it your own recording, or your own two pictures. You can name several videos at once, but only one with `--touch`.

Beside each video it writes these. `compare` writes only the files you name.

- `VIDEO.motion.json`: the findings
- `VIDEO.motion.png`: the frames around up to eight findings, when there are any from the first table below
- `VIDEO.finger.png`: the drag in ten pictures, with `--touch`

## What it finds in a recording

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

For iOS simulators, `motion-judge record` makes one drag, records it and writes the touch file. It uses
[agent-device](https://github.com/callstack/agent-device); open your app with that first.

```sh
# from y 600 to 300 in 0.9 s, then hold 0.3 s; x is 200; the screen is 402 points wide
motion-judge record drag.mp4 200 600 300:900:300 --width 402
motion-judge drag.mp4 --touch drag.touch.json
```

## Comparing two pictures

```sh
motion-judge compare first.png second.png [options]
```

The first picture is how it should be, or how it was; the second is what you are checking. Both must be equally wide. Every number is the
second less the first, in pixels: `dx` + is further right, `dy` + further down.

| Option | Does |
|---|---|
| `--region X0,Y0,X1,Y1` | reports only what lies in this box |
| `--ignore X0,Y0,X1,Y1` | leaves this box out, a clock say; may be given more than once |
| `--scale N` | pixels in a point: 3 or 2 on a phone, 1 on a plain desktop screen. The default is 3, so **set it** for anything else |
| `--tolerance PX` | how far off counts as a difference; 0.5 if left out |
| `--picture FILE.png` | draws the pages over each other, and the second beside them, with each difference boxed and numbered |
| `--json FILE` | writes the differences as JSON |
| `--time` | says how long it took |

It finds the flat grounds on each page, and the ink on them: letters, words, lines, rows of dots, hairlines, boxes and pictures. It matches
lines in order by the shapes of their words, so a paragraph only one page has is one difference, and what lies below still matches. A page
that is only scrolled is the same page.

| Difference | Means |
|---|---|
| `missing`, `extra` | only the first, or only the second, has it |
| `moved`, `resized` | it is somewhere else, or another size |
| `colour`, `weight` | it has another colour, or thicker or thinner strokes |
| `wrapped` | the same words break into lines elsewhere |
| `spacing` | a gap between lines is taller or shorter |

What many differences share is said once, as a **cause**, with the number that fixes it: all lines 2% too wide (`scale`), a tenth of a pixel
more between letters (`letter_spacing`), everything below a gap 3 px low (`shift_below`).

**`--in-place X0,Y0,X1,Y1`** compares one box pixel for pixel instead, for something that stands still, such as a toolbar. `--offset DX,DY`
says where that box lies in the second picture, and `--levels N` how far apart two colours may be in any channel (8).

## In a script

For recordings, `--json` prints one JSON document instead of the lines:

```sh
motion-judge flash.mp4 --json
```

```json
{"schema": "motion-judge/1", "videos": [{"video": "flash.mp4", "result": "findings", "frames": 77, "seconds": 1.4, "moving_frames": 59, "cuts_ms": [], "events": [{"frame": 43, "ms": 750, "kind": "flash", "size": 0.99, "y": 620, "text": "50 ms", "bands": 2, "bottom": 668}]}]}
```

`result` is `clean`, `findings` or `unreadable`. With `--touch`, those findings are
in `finger`, and notes in `notes`: `{"ms": 1300, "kind": "sprang-back", "left_at": 336, "rest_at": 600, "text": "…"}`.

`compare --json FILE` writes a file, because the lines are still printed. Its schema is `motion-judge-compare/1`:

- `differences`: each with `n` (its number in the picture), `kind`, `what`, `severity` (`high`, `medium` or `low`), where it is in the
  `first` and the `second` (`px` and `pt`, each x0, y0, x1, y1; or null), `dx`, `dy`, `dw`, `dh`, `first_colour`, `second_colour`, `pixels`
  (only in place), `cause` (its number, or null) and `note`
- `causes`: each with `n`, `kind`, `text`, `count`, `records` (the differences it explains), and the numbers to mend it with
- `scroll_px` and `shifts`: how much further down the second page stands, as a whole and from each row on
- `out_of_view`: what only one picture shows because the other is scrolled past it. Not a difference

Both have the same exit codes:

| Exit code | Means |
|---|---|
| 0 | clean, or no difference |
| 1 | findings, or differences |
| 2 | a video, picture or touch file could not be read, ffmpeg is missing, or the call was wrong |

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

ffmpeg decodes the video, shrinks it and makes it grey. Everything else is [Blood](https://blood-lang.org): [film.blood](src/film.blood) reads the pictures and when each was shown, [tracks.blood](src/tracks.blood) finds the
shifts, [judge.blood](src/judge.blood) and [follow.blood](src/follow.blood) hold the rules, and [draw.blood](src/draw.blood)
draws the pictures.

`compare` reads its pictures with Blood's own `image` package, the one package it uses. [marks.blood](src/compare/marks.blood) finds what
stands on a page, [align.blood](src/compare/align.blood) matches the two, [report.blood](src/compare/report.blood) measures each pair and
finds the causes, and [place.blood](src/compare/place.blood) compares in place. A letter's place is the centre of its ink.

## Coming from the Python version

The command line, exit codes and files are the same. Reported times are one frame later: they used to be one frame too early.

## Building it

It builds with [Blood](https://blood-lang.org) 0.0.19, and on Linux also needs Clang 16 or newer. `./build.sh` fetches the `image`
package and makes `out/motion-judge`.

## Tests

- `motion-judge --selftest` plants each fault except `late` in a drawn page, checks that it is found, and that a smooth scroll and
  a good drag are not flagged. It repeats the faults with every fifth picture missing, as a busy recorder leaves them.
- `motion-judge --selftest expected` also judges the clips as video files and compares with [expected/](expected), the findings of the
  Python and OpenCV version this one replaced: the same kind of finding, in the same band, within one frame. CI runs it on Linux
  for every change, and on macOS only for a release or when somebody starts it by hand (Actions, CI, Run workflow). So a green check on a
  pull request says nothing about macOS: start it there before merging what could differ.
- `blood test` changes drawn pages by a known amount and checks that `compare` says exactly that, and nothing of a pair that is the same.
- `tests/compare.sh` runs `compare` on the two example pages, and `record` against a stand-in for agent-device: we have not yet run this
  version of `record` on a simulator.

## What it can't tell

In a recording:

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

In two pictures:

- **It doesn't read.** Two words of the same shape are the same word to it.
- **It doesn't know which is right,** or whether a difference was meant.
- **A word missing from the middle of a line,** with its gap left open, is two differences in 2.2.0: the end of that line is missing, and a
  new one is extra. The code here already counts it as one.
- **Letters up to a pixel off** in a line that is right as a whole are one difference for the line: programs often put letters on whole pixels.
- **Very faint ink is missed:** less than about 12 levels a channel from what is behind it.
- **Photographs and what shows through a blur** are not understood, only seen as marks. Leave them out with `--ignore`, or compare them
  `--in-place`.
- **A wrong `--scale`** makes it take letters for boxes, or miss small ones.
- Both pictures must be equally wide: it does not compare a phone with a tablet.

## See also

[jankscan](https://github.com/stas4000/jankscan) looks for repeated and skipped frames in rendered videos. It needs only
Python and ffmpeg, and has a published benchmark, so use it to check a video you are about to post. motion-judge is for recordings of
an app's screen: it tracks which part moved and which way, and can compare that with the finger.

## Licence

[CC0-1.0](LICENSE). Use it for anything, with or without credit.
