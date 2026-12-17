"""Extract transparent PNG sprites from Black + White background screenshot pairs.

Uses exact two-background difference matting:
    alpha = 1 - ((R_w - R_b) + (G_w - G_b) + (B_w - B_b)) / (3 * 255)
    RGB   = RGB_black / alpha
"""

from __future__ import annotations

import argparse
import re
from collections import deque
from pathlib import Path

from PIL import Image


DEFAULT_IN_DIR = Path(__file__).resolve().parent / "Ingame Screenshots"
DEFAULT_OUT_DIR = Path(__file__).resolve().parent / "Weapon Sprites" / "Extracted From Ingame"
SUPPORTED_EXTS = {".png", ".bmp", ".tga"}


def difference_matte(black_im: Image.Image, white_im: Image.Image) -> Image.Image:
    """Compute exact RGBA foreground from black-background and white-background RGB images."""
    if black_im.size != white_im.size:
        raise ValueError(
            f"Image size mismatch: black={black_im.size} vs white={white_im.size}. "
            "Both screenshots must have identical dimensions."
        )

    w, h = black_im.size
    rb_bytes = black_im.convert("RGB").tobytes()
    rw_bytes = white_im.convert("RGB").tobytes()
    out = bytearray(w * h * 4)

    inv_denom = 1.0 / (3.0 * 255.0)
    min_alpha = 1.0 / 255.0

    for i in range(0, w * h * 3, 3):
        rb, gb, bb = rb_bytes[i], rb_bytes[i + 1], rb_bytes[i + 2]
        rw, gw, bw = rw_bytes[i], rw_bytes[i + 1], rw_bytes[i + 2]

        diff_sum = (rw - rb) + (gw - gb) + (bw - bb)
        alpha = 1.0 - diff_sum * inv_denom
        if alpha < min_alpha:
            continue
        if alpha > 1.0:
            alpha = 1.0

        inv_a = 1.0 / alpha
        r = int(round(rb * inv_a))
        g = int(round(gb * inv_a))
        b = int(round(bb * inv_a))
        a = int(round(alpha * 255.0))

        j = (i // 3) * 4
        out[j] = 255 if r > 255 else (0 if r < 0 else r)
        out[j + 1] = 255 if g > 255 else (0 if g < 0 else g)
        out[j + 2] = 255 if b > 255 else (0 if b < 0 else b)
        out[j + 3] = 255 if a > 255 else (0 if a < 0 else a)

    return Image.frombytes("RGBA", (w, h), bytes(out))


def clean_overlays_and_specks(rgba: Image.Image) -> Image.Image:
    """Remove border-touching overlays (e.g. Snipping Tool shadow) and isolated 1-2px specks."""
    w, h = rgba.size
    buf = bytearray(rgba.tobytes())
    n = w * h
    visited = bytearray(n)

    components: list[tuple[list[int], bool, int]] = []  # (indices, touches_border, max_alpha)

    for idx in range(n):
        a = buf[idx * 4 + 3]
        if a == 0 or visited[idx]:
            continue

        q = deque([idx])
        visited[idx] = 1
        comp: list[int] = []
        touches_border = False
        max_a = a

        while q:
            cur = q.popleft()
            comp.append(cur)
            ca = buf[cur * 4 + 3]
            if ca > max_a:
                max_a = ca
            x = cur % w
            y = cur // w
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                touches_border = True

            if x > 0:
                nb = cur - 1
                if not visited[nb] and buf[nb * 4 + 3] > 0:
                    visited[nb] = 1
                    q.append(nb)
            if x + 1 < w:
                nb = cur + 1
                if not visited[nb] and buf[nb * 4 + 3] > 0:
                    visited[nb] = 1
                    q.append(nb)
            if y > 0:
                nb = cur - w
                if not visited[nb] and buf[nb * 4 + 3] > 0:
                    visited[nb] = 1
                    q.append(nb)
            if y + 1 < h:
                nb = cur + w
                if not visited[nb] and buf[nb * 4 + 3] > 0:
                    visited[nb] = 1
                    q.append(nb)

        components.append((comp, touches_border, max_a))

    has_interior_subject = any((not tb) and len(c) >= 100 for c, tb, _ in components)

    for comp, touches_border, max_a in components:
        remove = False
        if has_interior_subject and touches_border:
            remove = True
        elif len(comp) <= 2 and max_a <= 2:
            remove = True

        if remove:
            for idx in comp:
                j = idx * 4
                buf[j] = buf[j + 1] = buf[j + 2] = buf[j + 3] = 0

    return Image.frombytes("RGBA", (w, h), bytes(buf))


def crop_tight(im: Image.Image, pad: int) -> Image.Image | None:
    bbox = im.getbbox()
    if bbox is None:
        return None
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(im.width, bbox[2] + pad)
    y1 = min(im.height, bbox[3] + pad)
    return im.crop((x0, y0, x1, y1))


def split_components(im: Image.Image, pad: int, merge_gap: int = 16) -> list[Image.Image]:
    """Split a multi-weapon canvas into separate tightly-cropped sprite images."""
    w, h = im.size
    ab = im.getchannel("A").tobytes()
    visited = bytearray(w * h)
    boxes: list[list[int]] = []

    for idx in range(w * h):
        if ab[idx] == 0 or visited[idx]:
            continue
        q = deque([idx])
        visited[idx] = 1
        minx = maxx = idx % w
        miny = maxy = idx // w
        area = 0
        while q:
            cur = q.popleft()
            area += 1
            x, y = cur % w, cur // w
            if x < minx: minx = x
            if x > maxx: maxx = x
            if y < miny: miny = y
            if y > maxy: maxy = y
            for nb in (
                cur - 1 if x > 0 else -1,
                cur + 1 if x + 1 < w else -1,
                cur - w if y > 0 else -1,
                cur + w if y + 1 < h else -1,
            ):
                if nb >= 0 and not visited[nb] and ab[nb] > 0:
                    visited[nb] = 1
                    q.append(nb)
        if area >= 16:
            boxes.append([minx, miny, maxx + 1, maxy + 1])

    # Merge bounding boxes within merge_gap pixels of each other
    merged = True
    while merged:
        merged = False
        new_boxes: list[list[int]] = []
        used = [False] * len(boxes)
        for i in range(len(boxes)):
            if used[i]:
                continue
            cur = list(boxes[i])
            used[i] = True
            changed = True
            while changed:
                changed = False
                for j in range(len(boxes)):
                    if used[j]:
                        continue
                    b = boxes[j]
                    if not (
                        cur[2] + merge_gap < b[0]
                        or b[2] + merge_gap < cur[0]
                        or cur[3] + merge_gap < b[1]
                        or b[3] + merge_gap < cur[1]
                    ):
                        cur[0] = min(cur[0], b[0])
                        cur[1] = min(cur[1], b[1])
                        cur[2] = max(cur[2], b[2])
                        cur[3] = max(cur[3], b[3])
                        used[j] = True
                        changed = True
                        merged = True
            new_boxes.append(cur)
        boxes = new_boxes

    boxes.sort(key=lambda b: (b[1] // 64, b[0]))
    crops: list[Image.Image] = []
    for x0, y0, x1, y1 in boxes:
        cx0 = max(0, x0 - pad)
        cy0 = max(0, y0 - pad)
        cx1 = min(w, x1 + pad)
        cy1 = min(h, y1 + pad)
        crops.append(im.crop((cx0, cy0, cx1, cy1)))
    return crops


def discover_pairs(in_dir: Path) -> list[tuple[str, Path, Path]]:
    """Find `<Name> Black.<ext>` + `<Name> White.<ext>` pairs (case-insensitive)."""
    blacks: dict[str, Path] = {}
    whites: dict[str, Path] = {}

    pattern = re.compile(r"^(.+?)[ _-]+(black|white)$", re.IGNORECASE)
    for p in sorted(in_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in SUPPORTED_EXTS:
            continue
        m = pattern.match(p.stem)
        if not m:
            continue
        base_name = m.group(1).strip()
        kind = m.group(2).lower()
        key = base_name.lower()
        if kind == "black":
            blacks[key] = p
        else:
            whites[key] = p

    pairs: list[tuple[str, Path, Path]] = []
    for key, bp in blacks.items():
        if key in whites:
            m = pattern.match(bp.stem)
            assert m is not None
            pairs.append((m.group(1).strip(), bp, whites[key]))
    return pairs


def extract_pair(black_path: Path, white_path: Path, pad: int, split: bool) -> list[Image.Image]:
    with Image.open(black_path) as ib, Image.open(white_path) as iw:
        matted = difference_matte(ib, iw)
    cleaned = clean_overlays_and_specks(matted)
    if split:
        return split_components(cleaned, pad=pad)
    cropped = crop_tight(cleaned, pad=pad)
    return [cropped] if cropped is not None else []


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract transparent PNGs from Black+White screenshot pairs.")
    parser.add_argument("--in", dest="in_dir", type=Path, default=DEFAULT_IN_DIR, help="Input screenshot folder")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output folder for batch mode")
    parser.add_argument("--black", type=Path, help="Single-pair black background screenshot")
    parser.add_argument("--white", type=Path, help="Single-pair white background screenshot")
    parser.add_argument("--out", type=Path, help="Single-pair output PNG path")
    parser.add_argument("--pad", type=int, default=2, help="Transparent padding around cropped sprite (default: 2)")
    parser.add_argument("--split", action="store_true", help="Split disconnected weapons on the same screenshot")
    args = parser.parse_args()

    if args.black or args.white or args.out:
        if not (args.black and args.white and args.out):
            parser.error("Single-pair mode requires --black, --white, and --out together.")
        results = extract_pair(args.black, args.white, pad=args.pad, split=args.split)
        if not results:
            raise RuntimeError("No foreground pixels extracted.")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if len(results) == 1:
            results[0].save(args.out, "PNG")
            print(f"Saved: {args.out} ({results[0].width}x{results[0].height})")
        else:
            for idx, im in enumerate(results, 1):
                p = args.out.with_name(f"{args.out.stem}_{idx:02d}{args.out.suffix}")
                im.save(p, "PNG")
                print(f"Saved: {p} ({im.width}x{im.height})")
        return

    pairs = discover_pairs(args.in_dir)
    if not pairs:
        print(f"No '<Name> Black.*' / '<Name> White.*' pairs found in {args.in_dir}")
        return

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, bp, wp in pairs:
        results = extract_pair(bp, wp, pad=args.pad, split=args.split)
        if not results:
            print(f"WARNING: Empty extraction for {name}")
            continue
        if len(results) == 1:
            out_p = args.out_dir / f"{name}.png"
            results[0].save(out_p, "PNG")
            print(f"Extracted {name}: {out_p} ({results[0].width}x{results[0].height})")
        else:
            for idx, im in enumerate(results, 1):
                out_p = args.out_dir / f"{name}_{idx:02d}.png"
                im.save(out_p, "PNG")
                print(f"Extracted {name} #{idx}: {out_p} ({im.width}x{im.height})")


if __name__ == "__main__":
    main()
