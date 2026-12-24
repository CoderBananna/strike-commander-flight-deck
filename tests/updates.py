"""Offline release tests. Do not contact GitHub or start Steam."""
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"SC-Deck"))
import flight

def release(tag, **opts):
    return dict(dict(tag_name=tag, prerelease=False, draft=False), **opts)

def message(tag, **opts):
    return flight.release_status(release(tag, **opts), "1.9.9")[1]

assert message("v1.10.0").startswith("Update available")
assert message("1.9.9").startswith("You have")
assert "ahead" in message("v1.8.9")
assert "Unexpected" in message("v1.10.0", draft=True)
assert "Unexpected" in message("v1.10.0", prerelease=True)
for tag in (None, 0, "v1.2", "1.10.0-rc1", "v1.2.3/other", "https://invalid.example"):
    assert "Unexpected" in message(tag)

with TemporaryDirectory() as tmp, patch("urllib.request.build_opener") as http:
    directory = Path(tmp)
    # A previous flight's choice must not disable controller navigation.
    # Never clear an unknown file, even if it has the same name.
    route = directory / "FD12.SEL"
    menu_env = {}
    flight.menu_input(directory, menu_env)
    assert menu_env["FD_MENU_PATH"] == flight.winpath(route)
    for value in (0, 76, 77, 153):
        route.write_bytes(bytes([value]))
        flight.menu_input(directory, menu_env)
        assert not route.exists()
    for data in (b"", b"\x9a", b"pilot"):
        route.write_bytes(data)
        try:
            flight.menu_input(directory, {})
        except flight.Issue:
            assert route.read_bytes() == data
        else:
            raise AssertionError("Unexpected file accepted as a route")
    inbox = directory / "FDUPD.DAT"
    request = http.return_value.open
    response = request.return_value.__enter__.return_value
    response.status = 200
    response.read.return_value = json.dumps(release("v2.2.0")).encode()
    def simulated_game(*args, **kwargs):
        time.sleep(0.5)
        request.assert_not_called()
        with inbox.open("r+b", buffering=0) as port:
            assert port.read(9)==b"FDCHK162-"
            port.seek(8)
            port.write(b"?")
            for i in range(50):
                time.sleep(.05)
                port.seek(0)
                result=port.read()
                if result[8:9]==b"!":
                    break
            assert len(result)==141 and result.startswith(b"FDCHK162!Latest on GitHub    2.2.0")
            assert b"Update available" in result
        time.sleep(.45)
        request.assert_called_once()
        assert request.call_args[0][0].full_url==flight.LATEST
    with patch.object(flight.subprocess, "run", simulated_game):
        flight.run_menu(["simulator"],directory,{})
    assert not inbox.exists()
    inbox.write_bytes(b"FDCHK162?")
    with patch.object(flight.subprocess,"run"):
        flight.run_menu(["simulator"],directory,{})
    request.assert_called_once()
    assert inbox.read_bytes()==b"FDCHK162?"
    response.read.return_value = b"{"
    assert "unavailable" in flight.check_updates()[0]
    request.side_effect = TimeoutError()
    assert "unavailable" in flight.check_updates()[0]
    request.side_effect = HTTPError(flight.LATEST, 429, "Limit", {}, None)
    assert "limiting" in flight.check_updates()[1]
print("OK  Portable version ordering, offline and rate limit handling, no startup check, one manual request, stale request ignored.")
