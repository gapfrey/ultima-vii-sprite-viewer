import os
import sys
import argparse
import multiprocessing as mp

import numpy as np
from PIL import Image

from .extractor import extract_shape


def load_binary(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def export_one(shape_id: int, frame_id: int, shapes_data: bytes, palette_data: bytes, out_dir: str) -> str:
    shape_df = extract_shape(shape_id, frame_id, shapes_data, palette_data)
    if shape_df is None or shape_df.empty:
        raise RuntimeError(f"No data for shape 0x{shape_id:03X} frame {frame_id}")

    pixels = shape_df["Pixels"].iloc[0]
    arr = np.array(pixels, dtype=np.uint8)

    img = Image.fromarray(arr)
    out_path = os.path.join(out_dir, f"shape_0x{shape_id:03X}_{frame_id}.png")
    img.save(out_path)
    return out_path


def _worker(args):
    shape_id, frame_id, shapes_data, palette_data, out_dir = args
    try:
        return export_one(shape_id, frame_id, shapes_data, palette_data, out_dir)
    except Exception as e:
        return f"ERROR shape 0x{shape_id:03X} frame {frame_id}: {e}"


def export_batch(
    shapes_data_path: str,
    palette_data_path: str,
    out_dir: str,
    shape_start: int,
    shape_end: int,
    frames: int,
    workers: int | None,
) -> None:
    ensure_dir(out_dir)
    shapes_data = load_binary(shapes_data_path)
    palette_data = load_binary(palette_data_path)

    tasks = [
        (shape_id, frame_id, shapes_data, palette_data, out_dir)
        for shape_id in range(shape_start, shape_end + 1)
        for frame_id in range(frames)
    ]

    if workers is None or workers <= 1:
        for t in tasks:
            res = _worker(t)
            if isinstance(res, str) and res.startswith("ERROR"):
                print(res)
    else:
        with mp.Pool(processes=workers) as pool:
            for res in pool.imap_unordered(_worker, tasks, chunksize=32):
                if isinstance(res, str) and res.startswith("ERROR"):
                    print(res)


def main():
    p = argparse.ArgumentParser(description="Ultima VII sprite extractor: SHAPES.VGA -> PNGs")
    p.add_argument("--shapes", required=True, help="Path to SHAPES.VGA")
    p.add_argument("--palette", required=True, help="Path to PALETTES.FLX")
    p.add_argument("--out", required=True, help="Output directory for PNGs")

    # Single export
    p.add_argument("--shape-id", type=lambda x: int(x, 0), help="Shape ID (accepts decimal or hex like 0x96)")
    p.add_argument("--frame-id", type=int, help="Frame ID (0-based)")

    # Batch export options
    p.add_argument("--shape-start", type=lambda x: int(x, 0), help="Start shape ID (accepts hex like 0x96)")
    p.add_argument("--shape-end", type=lambda x: int(x, 0), help="End shape ID (inclusive)")
    p.add_argument("--frames", type=int, default=32, help="Frames per shape to attempt (default: 32)")
    p.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="Parallel workers (default: CPU count)")

    args = p.parse_args()

    # Validate mode
    single_mode = args.shape_id is not None and args.frame_id is not None
    batch_mode = args.shape_start is not None and args.shape_end is not None

    if not single_mode and not batch_mode:
        print("Specify either single mode (--shape-id and --frame-id) or batch mode (--shape-start and --shape-end).")
        sys.exit(2)

    ensure_dir(args.out)

    if single_mode:
        shapes_data = load_binary(args.shapes)
        palette_data = load_binary(args.palette)
        try:
            out_path = export_one(args.shape_id, args.frame_id, shapes_data, palette_data, args.out)
            print(out_path)
        except Exception as e:
            print(f"ERROR: {e}")
            sys.exit(1)
        return

    # batch mode
    export_batch(
        shapes_data_path=args.shapes,
        palette_data_path=args.palette,
        out_dir=args.out,
        shape_start=args.shape_start,
        shape_end=args.shape_end,
        frames=args.frames,
        workers=args.workers,
    )


if __name__ == "__main__":
    main()


