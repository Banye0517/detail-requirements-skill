"""Stitch product detail body slices into a continuous 790px strip, build y-rulered contact sheets, and crop 9:16 modules."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def stitch_slices(slice_dir: Path, out_dir: Path, label: str = "detail") -> dict:
    files = sorted(p for p in slice_dir.iterdir() if p.is_file() and not p.name.startswith("."))
    target_w = 790
    valid = []
    for p in files:
        try:
            im = Image.open(p).convert("RGB")
            if im.width < 400 or im.height < 80:
                continue
            if im.width != target_w:
                im = im.resize((target_w, int(round(im.height * target_w / im.width))), Image.LANCZOS)
            valid.append((p.name, im))
        except Exception:
            continue
    if not valid:
        raise ValueError(f"No valid detail body images found in {slice_dir}")

    total_h = sum(im.height for _, im in valid)
    full = Image.new("RGB", (target_w, total_h), (255, 255, 255))
    cy, spans = 0, []
    for name, im in valid:
        full.paste(im, (0, cy))
        spans.append({"file": name, "y0": cy, "y1": cy + im.height})
        cy += im.height

    out_dir.mkdir(parents=True, exist_ok=True)
    full_path = out_dir / f"{label}_full.jpg"
    full.save(full_path, "JPEG", quality=93)

    # Render multi-column rulered contact sheet for visual module selection
    chunk_h, disp_w, ruler_w = 2800, 340, 64
    scale = disp_w / target_w
    n_cols = max(1, (total_h + chunk_h - 1) // chunk_h)
    sheet_w = 20 + n_cols * (ruler_w + disp_w + 16)
    sheet_h = 64 + int(chunk_h * scale) + 20
    sheet = Image.new("RGB", (sheet_w, sheet_h), (242, 246, 249))
    draw = ImageDraw.Draw(sheet)
    f = ImageFont.load_default()
    draw.rectangle([0, 0, sheet_w, 48], fill=(36, 85, 106))
    draw.text((14, 16), f"{label}  (790x{total_h} px)", font=f, fill="white")

    for ci in range(n_cols):
        ys, ye = ci * chunk_h, min(total_h, (ci + 1) * chunk_h)
        dh = int((ye - ys) * scale)
        thumb = full.crop((0, ys, target_w, ye)).resize((disp_w, dh), Image.LANCZOS)
        x0, y0 = 14 + ci * (ruler_w + disp_w + 16), 56
        sheet.paste(thumb, (x0 + ruler_w, y0))
        for oy in range(ys, ye + 1, 200):
            py = y0 + int((oy - ys) * scale)
            draw.line([x0 + ruler_w - 8, py, x0 + ruler_w + disp_w, py], fill=(215, 65, 65) if oy % 1000 == 0 else (185, 205, 218), width=1)
            draw.text((x0 + 2, max(y0, py - 6)), f"y{oy}", font=f, fill=(24, 52, 66))

    sheet_path = out_dir / f"{label}_sheet.jpg"
    sheet.save(sheet_path, "JPEG", quality=88)
    return {"full": str(full_path), "sheet": str(sheet_path), "width": target_w, "height": total_h, "spans": spans}


def crop_9_16(full_path: Path, y0: int, y1: int, out_path: Path, target_w: int = 900, target_h: int = 1600) -> str:
    full = Image.open(full_path).convert("RGB")
    w = full.width
    y0, y1 = max(0, y0), min(full.height, y1)
    sub = full.crop((0, y0, w, y1))
    sh = sub.height
    ratio = 9 / 16
    cur = w / sh

    def median_edge(box):
        px = list(sub.crop(box).getdata())
        rs = sorted(p[0] for p in px)
        gs = sorted(p[1] for p in px)
        bs = sorted(p[2] for p in px)
        m = len(px) // 2
        return (rs[m], gs[m], bs[m])

    if abs(cur - ratio) <= 0.025:
        ih = int(round(w / ratio))
        if sh >= ih:
            t = (sh - ih) // 2
            canvas = sub.crop((0, t, w, t + ih))
        else:
            iw = int(round(sh * ratio))
            t = (w - iw) // 2
            canvas = sub.crop((t, 0, t + iw, sh))
        note = f"完整9:16裁切 y{y0}–{y1}"
    elif cur < ratio:
        iw = int(round(sh * ratio))
        bg = median_edge((0, 0, 6, sh))
        canvas = Image.new("RGB", (iw, sh), bg)
        canvas.paste(sub, ((iw - w) // 2, 0))
        note = f"原模块 {w}×{sh} (y{y0}–{y1})，保比例左右补边至9:16"
    else:
        ih = int(round(w / ratio))
        tp = (ih - sh) // 2
        canvas = Image.new("RGB", (w, ih), median_edge((0, max(0, sh - 6), w, sh)))
        d = ImageDraw.Draw(canvas)
        d.rectangle([0, 0, w, tp + 2], fill=median_edge((0, 0, w, min(6, sh))))
        canvas.paste(sub, (0, tp))
        note = f"原模块 {w}×{sh} (y{y0}–{y1})，保比例上下补边至9:16"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((target_w, target_h), Image.LANCZOS).save(out_path, "JPEG", quality=92)
    return note


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_st = sub.add_parser("stitch")
    p_st.add_argument("slice_dir", type=Path)
    p_st.add_argument("out_dir", type=Path)
    p_st.add_argument("--label", default="detail")
    p_cr = sub.add_parser("crop")
    p_cr.add_argument("full_image", type=Path)
    p_cr.add_argument("y0", type=int)
    p_cr.add_argument("y1", type=int)
    p_cr.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.cmd == "stitch":
        print(json.dumps(stitch_slices(args.slice_dir, args.out_dir, args.label), ensure_ascii=False))
    else:
        print(json.dumps({"output": str(args.output), "crop_note": crop_9_16(args.full_image, args.y0, args.y1, args.output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
