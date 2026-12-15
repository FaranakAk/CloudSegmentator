"""List or extract single members of a remote ZIP via HTTP Range requests.

Reads only the ZIP end-of-central-directory, the central directory, and the
requested member's bytes; the archive itself is never downloaded. Standard
library only; ZIP64 aware; supports stored and deflated members.

Usage:
    python -I remote_zip_member.py list    <url> <output_listing_tsv>
    python -I remote_zip_member.py extract <url> <member_name> <output_path>
"""
import struct
import sys
import urllib.request
import zlib

UA = {"User-Agent": "research-metadata-script"}


def http_range(url, start, end):
    req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        if r.status != 206:
            raise RuntimeError(f"server did not honour Range (status {r.status})")
        total = int(r.headers["Content-Range"].split("/")[-1])
        return r.read(), total


def central_directory(url):
    tail, total = http_range(url, 0, 0)
    tail_len = min(total, 1 << 16)
    tail, _ = http_range(url, total - tail_len, total - 1)
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise RuntimeError("EOCD not found")
    _, _, _, _, n, cd_size, cd_off, _ = struct.unpack("<IHHHHIIH", tail[i:i + 22])
    if cd_off == 0xFFFFFFFF or n == 0xFFFF:  # ZIP64
        j = tail.rfind(b"PK\x06\x07")
        z64_off = struct.unpack("<Q", tail[j + 8:j + 16])[0]
        rec, _ = http_range(url, z64_off, z64_off + 55)
        n, cd_size, cd_off = struct.unpack("<QQQ", rec[32:56])
    cd, _ = http_range(url, cd_off, cd_off + cd_size - 1)
    entries, p = [], 0
    while p < len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        (method, crc, csize, usize, nlen, xlen, clen) = struct.unpack("<H4xIIIHHH", cd[p + 10:p + 34])
        lho = struct.unpack("<I", cd[p + 42:p + 46])[0]
        name = cd[p + 46:p + 46 + nlen].decode("utf-8", "replace")
        extra = cd[p + 46 + nlen:p + 46 + nlen + xlen]
        q = 0
        while q + 4 <= len(extra):  # ZIP64 extended info
            hid, hsz = struct.unpack("<HH", extra[q:q + 4])
            if hid == 0x0001:
                vals = list(struct.unpack(f"<{hsz // 8}Q", extra[q + 4:q + 4 + (hsz // 8) * 8]))
                if usize == 0xFFFFFFFF: usize = vals.pop(0)
                if csize == 0xFFFFFFFF: csize = vals.pop(0)
                if lho == 0xFFFFFFFF: lho = vals.pop(0)
            q += 4 + hsz
        entries.append({"name": name, "method": method, "crc": crc, "csize": csize,
                        "usize": usize, "offset": lho})
        p += 46 + nlen + xlen + clen
    return entries, total


def extract(url, member, out):
    entries, _ = central_directory(url)
    e = next(x for x in entries if x["name"] == member)
    hdr, _ = http_range(url, e["offset"], e["offset"] + 29)
    nlen, xlen = struct.unpack("<HH", hdr[26:30])
    start = e["offset"] + 30 + nlen + xlen
    data, _ = http_range(url, start, start + e["csize"] - 1)
    if e["method"] == 8:
        data = zlib.decompress(data, -15)
    elif e["method"] != 0:
        raise RuntimeError(f"unsupported compression method {e['method']}")
    if zlib.crc32(data) & 0xFFFFFFFF != e["crc"]:
        raise RuntimeError("CRC mismatch")
    with open(out, "wb") as f:
        f.write(data)
    print(f"extracted {member} ({len(data)} B, CRC ok) -> {out}")


def main():
    cmd = sys.argv[1]
    if cmd == "list":
        url, out = sys.argv[2:4]
        entries, total = central_directory(url)
        with open(out, "w", encoding="utf-8") as f:
            f.write(f"# archive_bytes={total}\tn_entries={len(entries)}\n")
            f.write("name\tcompressed_bytes\tuncompressed_bytes\tcrc32\n")
            for e in entries:
                f.write(f"{e['name']}\t{e['csize']}\t{e['usize']}\t{e['crc']:08x}\n")
        print(f"{len(entries)} entries listed -> {out}")
    elif cmd == "extract":
        extract(*sys.argv[2:5])


if __name__ == "__main__":
    main()
