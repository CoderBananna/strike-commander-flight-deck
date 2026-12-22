# Saves, campaign state and the simulator handoff

[Engine notes](README.md) · [Generator implementation](../../SC-Deck/operations.py) · [Checkpoint catalogue](../../SC-Deck/Missions.json)

Use a disposable copy of a profile with the game closed. The table covers the layouts accepted by Flight Deck 1.6.2. All offsets here are **zero-based decimal bytes**, and multi-byte numeric save fields are little-endian.

| Field | Main campaign | Tactical Operations |
|---|---|---|
| File | `.SAV`, 597 bytes | `.TO1`, 598 bytes |
| Signature | Bytes 0–6, ASCII `SCB1.22` | Same signature |
| Checkpoint | 7–10 | 7–10 |
| Progress flag used by generator | 11 + flag index | Same |
| Win marker used by generator | 267 + win index | Same |
| Stores | 367–384 | Same |
| Funds | 393–396, signed 32-bit | Same |
| Last name, first name, callsign | 457, 477, 497 | Same |
| Day value used by checkpoints | 592 | 593 |

The name fields each occupy 20 bytes. The generator uses up to 19 ASCII characters plus zero padding. The DOS filename uses up to eight characters before the extension. A neighbouring `.fdname` is Flight Deck's UTF-8 label. The game reads the DOS save independently of this label.

### Inventory and money

Each entry is an unsigned 16-bit quantity. The order on disk differs from the order in the editor.

| Offset | Store | Offset | Store | Offset | Store |
|---|---|---|---|---|---|
| 367 | AIM-9J | 369 | AIM-9M | 371 | AMRAAM |
| 373 | Durandal | 375 | Mk 20 | 377 | Mk 82 |
| 379 | GBU-15 | 381 | Pods | 383 | AGM-65D |

Multiply the funds value by 1,000 for the dollar amount displayed in the ledger. A stored value of 3,350 is $3,350,000. The editor limits new amounts to $0–$999,999,000 in $1,000 steps and stores to 0–999. Those are editor limits. Other values may fit the fields without behaving correctly in the game.

### Why a mission number is insufficient

The generator has two paths. Editing a matching existing record without choosing a checkpoint preserves the other bytes. Selecting a checkpoint builds a fresh campaign-specific state, carries across inventory and funds, then applies the requested identity, amounts and progress.

For the second path, the four checkpoint bytes are 255, stage, after and room. The generator sets the entries in the checkpoint's `flags` and `wins` lists and writes its day value. For example, main campaign 1A uses 255, 0, 1, 20 and day 1. The expansion A1 uses the same four values and day 2, alongside different initial tables. The two formats share a signature but require their own initial records. Changing a file extension cannot convert a campaign.

The catalogue in this revision has 45 main and 30 expansion checkpoints. The mission picker also has a main-game entry without a checkpoint. Launching a practice mission and reconstructing campaign progress are different operations. Earlier [verification notes](../../SC-Deck/Checks.txt) cover simulator entry for all 75 generated checkpoints and ledger checks. They do not establish every later story branch.

### From briefing to debrief

1. The simulator receives scenario and stores data through `OP2MISN.IFF`. Our isolated mission runner stages the matching terrain pack and a prepared handoff. It can launch a sortie without writing a campaign save.
2. While in flight the harness records the weapon owner's offset, first assigned aircraft, subsequent targets, pilot awareness, distance and sampled positions. See the [object table](README.md#a-live-flight-snapshot).
3. After leaving the flight, inspect a **fresh** `MISN2OP.IFF`. The campaign harness finds `KILL`, reads the next four bytes as a big-endian payload length and walks 12-byte records. In these samples the six bytes at record+4 identify `PLAYER`. The first two bytes are a little-endian credit count. Check bounds and reject missing or ambiguous results.

Compare debrief credit with the weapon trace and damage indicator. A lost lock, secondary target and nonfatal impact can all score zero. A stale debrief file can also make a failed launch appear to have completed. Use a fresh directory for each attempt or verify the file was created during that run.

### Related input state

The CD test profile's `OPTIONS.CFG` is 50 bytes. Its input byte is at 15 and intelligence is at 32. F1.4 used intelligence offset 30. For CD joystick sessions, [the DOS helper](../../SC-Deck/Source/stick.py) saves the input choice and existing calibration records, sets the input byte to 2 and supplies `JOYA.DAT` and `JOYB.DAT` with 17 little-endian words each. These files describe the emulated gameport. Host deadzones and direction filtering run before that stage. A physical device, Steam Input, the host reader and the DOS calibration can each influence the same axis.
