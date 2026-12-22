"""Read selected Strike Commander fields without modifying a file. Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

STANDARD = "a29d8fbcac61436eb4b67b430886122db74cb63568790f99aa4b49d0c05d7c7f"
STORES = ("AIM-9J", "AIM-9M", "AMRAAM", "Durandal", "Mk 20",
          "Mk 82", "GBU-15", "Pods", "AGM-65D")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect(data, suffix):
    suffix = suffix.lower()
    if suffix in (".sav", ".to1"):
        expansion = suffix == ".to1"
        require(len(data) == 597 + expansion and data[:7] == b"SCB1.22",
                "Unrecognised save length or signature")
        return dict(campaign="Tactical Operations" if expansion else "Main",
                    progression_bytes=list(data[7:11]), day=data[592 + expansion],
                    dollars=1000 * struct.unpack_from("<i", data, 393)[0],
                    stores=dict(zip(STORES, struct.unpack_from("<9H", data, 367))))
    if suffix == ".exe":
        require(data[:2] == b"MZ" and len(data) >= 28, "Missing MZ header")
        last, pages, count, paras = struct.unpack_from("<4H", data, 2)
        extent = (pages - 1) * 512 + (last or 512)
        table = struct.unpack_from("<H", data, 24)[0]
        require(last < 512 and 28 <= paras * 16 <= extent <= len(data)
                and table + count * 4 <= paras * 16, "Invalid MZ extent or relocations")
        digest = hashlib.sha256(data).hexdigest()
        report = dict(sha256=digest, size=len(data), header=paras * 16,
                      relocations=count, declared_extent=extent, tail=len(data) - extent)
        if digest == STANDARD:
            for label, site in (("terrain", 0x3A6B5), ("draw", 0x30F02)):
                require(data[site] == 0x9A, "Unexpected call opcode")
                offset, segment = struct.unpack_from("<HH", data, site + 1)
                report[label + "_file_offset"] = hex(paras * 16 + segment * 16 + offset)
        return report
    if suffix == ".pak":
        # Narrow signature for the three observed descriptors, not a general PAK parser.
        start = data.find(b"ELEV" + struct.pack(">I", 138))
        require(start >= 0 and start + 146 <= len(data), "Expected ELEV block absent")
        rows = []
        for i in range(3):
            p = start + 8 + 46 * i
            width, spacing = struct.unpack_from("<HH", data, p)
            rows.append(dict(offset=hex(p), width=width, spacing=spacing,
                             field_8=struct.unpack_from("<I", data, p + 8)[0]))
        return dict(elev=rows)
    if suffix == ".iff":
        require(len(data) >= 12 and data[:4] == b"FORM" and data[8:12] == b"INVN",
                "Expected an INVN debrief")
        end = 8 + struct.unpack_from(">I", data, 4)[0]
        require(12 <= end <= len(data), "Invalid FORM extent")
        counts = []
        p = 12
        while p < end:
            require(p + 8 <= end, "Short chunk header")
            tag = data[p:p + 4]
            n = struct.unpack_from(">I", data, p + 4)[0]
            p += 8
            require(p + n + (n % 2) <= end, "Truncated chunk")
            if tag == b"KILL":
                require(n % 12 == 0, "Unexpected KILL record length")
                counts.extend(struct.unpack_from("<H", data, k)[0]
                              for k in range(p, p + n, 12)
                              if data[k + 4:k + 10] == b"PLAYER")
            p += n + (n % 2)
        require(len(counts) == 1, "Expected a unique PLAYER record")
        return dict(player_credit=counts[0])
    raise ValueError("Expected EXE, SAV, TO1, PAK or debrief IFF")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.file.read_bytes(), args.file.suffix), indent=2))
    except (OSError, ValueError, struct.error) as error:
        parser.error(str(error))
