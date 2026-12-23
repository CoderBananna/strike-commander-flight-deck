"""Check published counts, the offline help links and the allowed game-independent files."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "SC-Deck"

def rows(f):
    with f.open(encoding="utf-8-sig", newline="") as reader:
        return list(csv.DictReader(reader))

shots = rows(DECK / "Campaign shots.csv")
cases = json.loads((ROOT / "tests/cases.json").read_text())
assert len(shots) == 51 and len(cases) == 17
for setting in ("Ace", "Veteran", "Rookie"):
    batch = [row for row in shots if row["difficulty"] == setting]
    assert [int(row["shot"]) for row in batch] == list(range(1, 18))
    for row, case in zip(batch, cases):
        assert [row["setup"]] + [int(row[key]) for key in ("offset", "wait", "T_presses", "delay")] == case
    for version, kills, matches, targets in (("Standard", 6, 11, 9), ("Experiment", 1, 8, 2)):
        assert sum(int(item["F1.4_credit"]) for item in batch) == 8
        assert sum(int(item[version + "_credit"]) for item in batch) == kills
        assert sum(item[version + "_credit"] == item["F1.4_credit"] for item in batch) == matches
        assert sum(item[version + "_target"] == item["F1.4_target"] for item in batch) == targets
for name, key, total, matches in [("Training flights", "match", 32, 29), ("Ground weapons", "credit_matches_stock", 14, 12)]:
    data = rows(ROOT / "results" / (name + ".csv"))
    assert len(data) == total and sum(item[key] == "True" for item in data) == matches
for filename in ("Manual.html", "Campaign comparison.html", "Controls.html"):
    text = (DECK / filename).read_text(encoding="utf-8-sig")
    for ref in re.findall(r'(?:href|src)="([^"]+)"', text):
        if ref.startswith("https://"):
            assert ref.startswith("https://github.com/"), ref
        elif ref.startswith("#"):
            assert ('id="' + ref[1:] + '"') in text, ref
        else:
            assert (DECK / unquote(ref)).is_file(), ref
print("Verified 51 paired shots, training and ground totals, and offline guide links.")
