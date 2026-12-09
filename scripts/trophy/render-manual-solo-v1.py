"""Render the user-selected Trophy dancer from manually annotated horizontal centers."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.interpolate import PchipInterpolator


def render(source, anchors, output):
    with anchors.open(encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        points = [(float(row["seconds"]), float(row["x"])) for row in reader]
    times, centers = np.asarray(points).T
    if not np.isfinite(points).all() or not np.all(np.diff(times) > 0):
        raise ValueError("Anchors must be finite and in increasing time order")
    if not np.all((0 <= centers) & (centers < 850)):
        raise ValueError("Horizontal anchors must be source pixel coordinates")
    if times[0] > 3 or times[-1] < 183:
        raise ValueError("The anchors must cover the footage")
    fps, count, width = 24, 4484, 270
    frame_times = np.arange(count) / fps
    path = PchipInterpolator(times, centers)(np.clip(frame_times, times[0], times[-1]))
    left = np.clip(2 * np.rint((path - width / 2) / 2), 0, 850 - width).astype(int)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        directory = Path(temporary)
        commands = directory / "crop.txt"
        commands.write_text("".join(
            f"{max(0, t - .010):.5f} crop@follow x {x};\n"
            for i, (t, x) in enumerate(zip(frame_times, left))
            if i == 0 or x != left[i - 1]
        ))
        video = directory / "solo.mp4"
        filters = f"sendcmd=f=crop.txt,crop@follow={width}:480:{left[0]}:0,setsar=1"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0", "-vf", filters, "-fps_mode", "passthrough",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", str(video),
        ], cwd=directory, check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(video),
                        "-map", "0:v", "-map", "0:a", "-f", "null", "-"], check=True)
        video.rename(output)
    print(f"{len(points)} anchors, {count} source frames, horizontal crop {left.min()}..{left.max()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for argument in ("source", "anchors", "output"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    render(args.source.resolve(), args.anchors.resolve(), args.output.resolve())
