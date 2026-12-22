"""
PDF Compressor
--------------
Drops PDFs from an input folder, compresses them under a target size
(default 4 MB) by recompressing embedded images, and writes the result
to an output folder.

Usage:
    python compress.py                     # process input/ -> output/, target 4MB
    python compress.py --target-mb 2        # custom target size
    python compress.py --watch              # keep watching input/ for new files
    python compress.py file.pdf out.pdf     # compress a single file
"""

import argparse
import io
import sys
import time
from pathlib import Path

import pikepdf
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_DIR = BASE_DIR / "input"
DEFAULT_OUTPUT_DIR = BASE_DIR / "output"

# (jpeg_quality, resolution_scale) pairs, mild -> aggressive
ATTEMPTS = [
    (90, 1.0),
    (80, 1.0),
    (70, 1.0),
    (60, 0.85),
    (50, 0.85),
    (40, 0.7),
    (30, 0.7),
    (20, 0.5),
]

# skip recompressing these: 1-bit masks/line-art, already-tiny images
MIN_IMAGE_BYTES_TO_TOUCH = 8 * 1024


def human_mb(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f}MB"


def recompress_images(pdf: pikepdf.Pdf, quality: int, scale: float) -> None:
    for page in pdf.pages:
        for image_obj in page.get_images().values():
            try:
                raw_len = len(image_obj.read_raw_bytes())
            except Exception:
                continue

            if raw_len < MIN_IMAGE_BYTES_TO_TOUCH:
                continue

            bpc = int(image_obj.get("/BitsPerComponent", 8))
            if bpc == 1:
                continue  # stencil mask / line art, don't JPEG-encode

            try:
                pdf_image = pikepdf.PdfImage(image_obj)
                pil_image = pdf_image.as_pil_image()
            except Exception:
                continue

            if pil_image.mode in ("RGBA", "LA", "P"):
                pil_image = pil_image.convert("RGBA")
                background = Image.new("RGB", pil_image.size, (255, 255, 255))
                background.paste(pil_image, mask=pil_image.split()[-1])
                pil_image = background
            elif pil_image.mode not in ("RGB", "L", "CMYK"):
                pil_image = pil_image.convert("RGB")

            if scale < 1.0:
                new_w = max(1, int(pil_image.width * scale))
                new_h = max(1, int(pil_image.height * scale))
                pil_image = pil_image.resize((new_w, new_h), Image.LANCZOS)

            buffer = io.BytesIO()
            try:
                pil_image.save(buffer, format="JPEG", quality=quality, optimize=True)
            except Exception:
                continue
            new_bytes = buffer.getvalue()

            if len(new_bytes) >= raw_len:
                continue  # not worth replacing

            image_obj.write(new_bytes, filter=pikepdf.Name.DCTDecode)
            image_obj.ColorSpace = (
                pikepdf.Name.DeviceGray
                if pil_image.mode == "L"
                else pikepdf.Name.DeviceRGB
            )
            image_obj.BitsPerComponent = 8
            image_obj.Width = pil_image.width
            image_obj.Height = pil_image.height
            if "/SMask" in image_obj:
                del image_obj["/SMask"]
            if "/Decode" in image_obj:
                del image_obj["/Decode"]


def compress_pdf(input_path: Path, output_path: Path, target_mb: float) -> bool:
    target_bytes = int(target_mb * 1024 * 1024)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # cheap pass first: just recompress streams/objects, no image loss
    with pikepdf.open(input_path) as pdf:
        pdf.save(
            output_path,
            compress_streams=True,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
        )

    if output_path.stat().st_size <= target_bytes:
        return True

    best_size = output_path.stat().st_size
    for quality, scale in ATTEMPTS:
        with pikepdf.open(input_path) as pdf:
            recompress_images(pdf, quality, scale)
            pdf.save(
                output_path,
                compress_streams=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
            )
        size = output_path.stat().st_size
        best_size = min(best_size, size)
        if size <= target_bytes:
            return True

    return False


def process_folder(input_dir: Path, output_dir: Path, target_mb: float) -> None:
    pdfs = sorted({p.resolve() for p in input_dir.glob("*.pdf")} | {p.resolve() for p in input_dir.glob("*.PDF")})
    if not pdfs:
        print(f"No PDF files found in {input_dir}")
        return

    for pdf_path in pdfs:
        out_path = output_dir / pdf_path.name
        original_size = pdf_path.stat().st_size
        print(f"Compressing {pdf_path.name} ({human_mb(original_size)}) ...")
        try:
            ok = compress_pdf(pdf_path, out_path, target_mb)
        except Exception as exc:
            print(f"  FAILED: {exc}")
            continue
        final_size = out_path.stat().st_size
        status = "OK" if ok else "still above target"
        print(
            f"  -> {out_path.name}: {human_mb(final_size)} ({status}, "
            f"target {target_mb}MB)"
        )


def watch_folder(input_dir: Path, output_dir: Path, target_mb: float, interval: int):
    print(f"Watching {input_dir} every {interval}s. Press Ctrl+C to stop.")
    seen = set()
    try:
        while True:
            pdfs = {p.resolve() for p in input_dir.glob("*.pdf")} | {p.resolve() for p in input_dir.glob("*.PDF")}
            new_files = pdfs - seen
            for pdf_path in sorted(new_files):
                out_path = output_dir / pdf_path.name
                original_size = pdf_path.stat().st_size
                print(f"Compressing {pdf_path.name} ({human_mb(original_size)}) ...")
                try:
                    ok = compress_pdf(pdf_path, out_path, target_mb)
                    final_size = out_path.stat().st_size
                    status = "OK" if ok else "still above target"
                    print(f"  -> {out_path.name}: {human_mb(final_size)} ({status})")
                except Exception as exc:
                    print(f"  FAILED: {exc}")
            seen = pdfs
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped watching.")


def main():
    parser = argparse.ArgumentParser(description="Compress PDFs under a target size.")
    parser.add_argument("input", nargs="?", help="single input PDF (optional)")
    parser.add_argument("output", nargs="?", help="single output PDF (optional)")
    parser.add_argument("--input-dir", default=str(DEFAULT_INPUT_DIR))
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--target-mb", type=float, default=4.0)
    parser.add_argument("--watch", action="store_true", help="keep watching input dir")
    parser.add_argument("--interval", type=int, default=5, help="watch poll interval (s)")
    args = parser.parse_args()

    if args.input:
        in_path = Path(args.input).resolve()
        out_path = Path(args.output).resolve() if args.output else in_path.with_name(
            in_path.stem + "_compressed.pdf"
        )
        print(f"Compressing {in_path.name} ({human_mb(in_path.stat().st_size)}) ...")
        ok = compress_pdf(in_path, out_path, args.target_mb)
        final_size = out_path.stat().st_size
        status = "OK" if ok else "still above target"
        print(f"-> {out_path}: {human_mb(final_size)} ({status})")
        sys.exit(0 if ok else 1)

    input_dir = Path(args.input_dir).resolve()
    output_dir = Path(args.output_dir).resolve()
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.watch:
        watch_folder(input_dir, output_dir, args.target_mb, args.interval)
    else:
        process_folder(input_dir, output_dir, args.target_mb)


if __name__ == "__main__":
    main()
