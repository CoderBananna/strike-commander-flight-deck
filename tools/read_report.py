"""Read one Flight Deck report offline. Pass QR photos, scanner .txt files
or pipe one scanned FDZ1 code per line. Only photos need Pillow and zxing-cpp.
"""
import argparse
from pathlib import Path
import re
import sys
import zlib

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
PACKET = re.compile(r"FDZ1:([0-9A-F]{8}):([1-9]\d?)/([1-9]\d?):(.{1,876}):")
MAX_BYTES = 65536


def unbase45(text):
    """RFC 9285. The alphabet includes a literal space."""
    result = bytearray()
    for i in range(0,len(text),3):
        group = text[i:i+3]
        value = sum(ALPHABET.index(c)*45**j for j,c in enumerate(group))
        if len(group)==1 or value >= 1 << (8*(len(group)-1)):
            raise ValueError("Damaged Base45 payload.")
        result.extend(value.to_bytes(len(group)-1,"big"))
    return bytes(result)


def decode(codes):
    pages = {}
    batch = None
    for code in codes:
        part = PACKET.fullmatch(code.strip())
        if not part:
            raise ValueError("Expected a full compressed QR starting with FDZ1. Plain codes can be read directly.")
        tag, index, total, payload = part.groups()
        index,total = int(index),int(total)
        if total>64 or index>total:
            raise ValueError("Invalid page number.")
        if batch is not None and batch!=(tag,total):
            raise ValueError("These photos belong to different reports.")
        batch = tag,total
        if index in pages and pages[index]!=payload:
            raise ValueError("Conflicting copies of the same page.")
        pages[index] = payload
    if batch is None:
        raise ValueError("No report found.")
    missing = [str(i) for i in range(1,total+1) if i not in pages]
    if missing:
        raise ValueError("Missing QR page(s) "+", ".join(missing))
    data = unbase45("".join(pages[i] for i in range(1,total+1)))
    stream = zlib.decompressobj()
    try:
        text = stream.decompress(data,MAX_BYTES+1)
    except zlib.error as exc:
        raise ValueError("Damaged report. Please scan the codes again.") from exc
    if (len(text)>MAX_BYTES or not stream.eof or stream.unused_data or
            stream.unconsumed_tail or zlib.adler32(text)!=int(tag,16)):
        raise ValueError("Report is incomplete, too large or failed its checksum.")
    if any(c not in (9,10,13) and not 32<=c<127 for c in text):
        raise ValueError("Unexpected characters in this diagnostic report.")
    return text.decode("ascii")


def read_file(path):
    if path.suffix.lower()==".txt":
        return path.read_text(encoding="utf-8-sig").splitlines()
    from PIL import Image, ImageOps
    import zxingcpp
    with Image.open(path) as image:
        if image.width*image.height>55_000_000:
            raise ValueError("Crop the picture to the QR code first.")
        codes = zxingcpp.read_barcodes(ImageOps.exif_transpose(image).convert("L"),
                                       formats=zxingcpp.BarcodeFormat.QRCode)
    if not codes:
        raise ValueError("Couldn’t read a QR. Include the white border in your photo.")
    return [code.text for code in codes]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos",nargs="*",type=Path)
    opts=parser.parse_args()
    try:
        lines = (code for p in opts.photos for code in read_file(p)) if opts.photos else sys.stdin
        result = decode(line for line in lines if line.strip())
    except ImportError:
        parser.error("To read photos, install Pillow and zxing-cpp. Scanned text needs only Python.")
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(result.encode("ascii"))


if __name__=="__main__":
    main()
