# Expected findings

The findings for each clip `motion-judge --examples` draws, as the Python and OpenCV version of this tool reported them. It gave each
picture the time of the frame before it; for these files that was corrected, so every picture has its own time. CI compares the
program's own reports with them (`src/golden.blood`).
