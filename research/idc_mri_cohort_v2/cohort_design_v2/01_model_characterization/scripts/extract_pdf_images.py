"""Extract embedded raster images from a PDF using only the standard library.

Handles DCTDecode (written as .jpg) and FlateDecode DeviceRGB/DeviceGray 8-bit
images (written as .png). Used to view figures of papers when no PDF renderer is
available. Does not execute anything from the PDF.

Usage:
    python -I extract_pdf_images.py <pdf_path> <output_dir> [min_bytes]
"""
import os
import re
import struct
import sys
import zlib


def png_bytes(width, height, channels, raw):
    color_type = {1: 0, 3: 2}[channels]
    stride = width * channels
    rows = b"".join(b"\x00" + raw[y * stride:(y + 1) * stride] for y in range(height))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def main():
    pdf, out = sys.argv[1], sys.argv[2]
    min_bytes = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
    os.makedirs(out, exist_ok=True)
    data = open(pdf, "rb").read()
    n = 0
    for m in re.finditer(rb"(\d+) 0 obj\s*<<(.*?)>>\s*stream\r?\n", data, re.S):
        d = m.group(2)
        if b"/Image" not in d:
            continue
        lm = re.search(rb"/Length (\d+)(?! 0 R)", d)
        if not lm:
            continue
        start = m.end()
        stream = data[start:start + int(lm.group(1))]
        if len(stream) < min_bytes:
            continue
        w = int(re.search(rb"/Width (\d+)", d).group(1))
        h = int(re.search(rb"/Height (\d+)", d).group(1))
        name = f"obj{m.group(1).decode()}_{w}x{h}"
        if b"/DCTDecode" in d:
            open(os.path.join(out, name + ".jpg"), "wb").write(stream)
            n += 1
        elif b"/FlateDecode" in d and b"/BitsPerComponent 8" in d and b"/DecodeParms" not in d:
            ch = 3 if b"/DeviceRGB" in d else 1 if b"/DeviceGray" in d else None
            if ch is None:
                continue
            try:
                raw = zlib.decompress(stream)
            except zlib.error:
                continue
            if len(raw) != w * h * ch:
                continue
            open(os.path.join(out, name + ".png"), "wb").write(png_bytes(w, h, ch, raw))
            n += 1
    print(f"extracted {n} images to {out}")


if __name__ == "__main__":
    main()
