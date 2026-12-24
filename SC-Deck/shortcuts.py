"""Preserve other Steam shortcuts byte for byte, including nested tags."""
import struct
import zlib

TITLE = "Strike Commander - Flight Deck"
STUDIO = "Strike Commander - Asset Studio"


def check(ok):
    if not ok:
        raise ValueError("Unexpected Steam shortcuts file. No shortcuts changed.")


def parse(data):
    pos = 0

    def take(n):
        nonlocal pos
        check(pos+n <= len(data))
        pos += n
        return data[pos-n:pos]

    def string():
        end = data.find(b'\0', pos)
        check(end >= pos)
        return take(end-pos+1)[:-1]

    def group(depth):
        check(depth < 20)
        rows = []
        while True:
            start = pos
            kind = take(1)[0]
            if kind == 8:
                return rows
            key = string()
            if kind == 0:
                value = group(depth+1)
            elif kind == 1:
                value = string()
            else:
                check(kind in (2, 3, 4, 6, 7, 10))
                value = take(8 if kind in (7, 10) else 4)
            rows.append((key, value, data[start:pos]))

    root = group(0)
    check(pos == len(data) and len(root) == 1 and root[0][0].lower() == b'shortcuts')
    rows = root[0][1]
    check(isinstance(rows, list) and len(set(k for k, _, _ in rows)) == len(rows))
    for k, row, _ in rows:
        check(k.isdigit() and isinstance(row, list))
    return rows


def fields(row):
    result = {k.lower(): v for k, v, _ in row}
    check(len(result) == len(row))
    return result


def encode(key, value):
    if isinstance(value, int):
        return b'\2'+key+b'\0'+struct.pack('<I', value)
    return b'\1'+key+b'\0'+value+b'\0'


def update(data, script, prior=None, remove=False, name=TITLE, icon=None):
    exe = ('"'+str(script)+'"').encode()
    title = name.encode()
    art = str(icon).encode() if icon else b""
    appid = zlib.crc32(exe+title) | 0x80000000
    if prior:
        appid = prior['id']
    head = b'\0shortcuts\0'
    rows = [] if data is None else parse(data)
    match = None
    for key, row, raw in rows:
        f = fields(row)
        if f.get(b'appid') == struct.pack('<I', appid) or f.get(b'appname', b'').lower() == title.lower():
            if (match is not None or not prior or f.get(b'appname') != title or
                    f.get(b'appid') != struct.pack('<I', appid) or
                    f.get(b'exe') != prior['exe'].encode() or f.get(b'launchoptions', b'')):
                raise ValueError("An existing shortcut conflicts with Flight Deck. Kept it unchanged. Check its name and launch options.")
            match = key
    result = []
    for key, row, raw in rows:
        if key == match:
            if remove:
                continue
            if exe != prior['exe'].encode():
                raise ValueError("Flight Deck moved. Remove its old integration before setting it up here.")
            # Older kits created blank icons. Keep custom icons and all
            # other Steam-owned fields byte for byte, including tags.
            if art and not fields(row).get(b"icon"):
                body = b"".join(encode(k,art) if k.lower()==b"icon" else field for k,v,field in row)
                if b"icon" not in fields(row):
                    body += encode(b"icon",art)
                raw = b"\0"+key+b"\0"+body+b"\10"
        result.append(raw)
    if match is None and not remove:
        key = str(1+max((int(k) for k, _, _ in rows), default=-1)).encode()
        values = [(b'appid', appid), (b'AppName', title), (b'Exe', exe),
                  (b'StartDir', ('"'+str(script.parent)+'"').encode()), (b'icon', art),
                  (b'ShortcutPath', b''), (b'LaunchOptions', b''), (b'IsHidden', 0),
                  (b'AllowDesktopConfig', 1), (b'AllowOverlay', 1), (b'openvr', 0),
                  (b'Devkit', 0), (b'DevkitGameID', b''), (b'DevkitOverrideAppID', 0),
                  (b'LastPlayTime', 0), (b'FlatpakAppID', b'')]
        result.append(b'\0'+key+b'\0'+b''.join(encode(k,v) for k,v in values)+b'\0tags\0\10\10')
    out = head+b''.join(result)+b'\10\10'
    parse(out)
    if not result and (prior or {}).get('created'):
        out = None
    return out, dict(id=appid, exe=exe.decode(), created=prior['created'] if prior else data is None)
