# Operation Southwind | Live aircraft inspection

### What the player sees

Enable **Automatic inspection** in **Campaigns → Operation Southwind → Squadron**. It is on by default. A returning F-16 gets an itemised account of the damaged systems. Fuel 7/15 means seven damage points out of a possible fifteen. The readings come from the running simulator. Southwind supplies the prices.

| Condition | Southwind repair charge |
| --- | ---: |
| All 24 systems undamaged | $0 |
| 1–9 points | $60,000 |
| 10 points or more, or complete failure of the engine or flight controls | $180,000 |
| Aircraft lost | No repair charge. The separate $500,000 aircraft loss applies. |

Clear **Pay for repairs on return** before takeoff to decide when to spend the money. A damaged aircraft remains unavailable until payment, including when funds fall short. Automatic repairs are paid after the flight fee and overhead. The saved event records the inspection and the actual repair order. Loading or reviewing a saved result cannot charge it again.

This preview covers Southwind's Windows F-16 sorties. The portable companion can review the log. The two stock careers and their saves do not use the recorder. Both original and enhanced graphics use the Flight Deck host while recording. Disable recording to use the usual runtime for the selected graphics option. If the recorder is unavailable or the reading cannot be verified, the manual inspection remains available.

### How the reading is captured

The simulator writes the outcome, ordnance, aircraft losses, deaths and score to MISN2OP.IFF. The tested file does not include the damage accumulated by a surviving F-16. The launcher issues a new random identifier to one child process. Between emulator steps the host follows the player's aircraft, while it still exists. No guest memory, input or simulated clock is changed.

| Address in the tested CD layout | Meaning and validation |
| --- | --- |
| Guest DS base 0x6FC10, word at +0x5092 | Near player aircraft pointer. Require class 0x25F6 and player side 1. |
| Aircraft +14 and +94 decimal | Model and damage references. Resolve as 0x108000 + low word + 16 × high word in this verified emulator layout. Check bounds and F-16DES. |
| Damage record +69, +71, +72 | Player backlink, component count and ordered index list. Require 24 distinct indices in the supported layout. |
| Component slot j, damage record +j and +23+j | Capacity and accumulated damage. Slots 0 through 22 run from engine to hardpoint eight. The existing flight-control correction uses slot 96, so flight-control damage is at +119. |

Require an initially clean aircraft and at least 60 valid samples. A changed owner, body, capacities or a decrease in the recorded damage invalidates this capture. The observer keeps the peak values while the object remains valid. A shutdown signal ends sampling before the core can release the memory. No scans of other Windows processes are involved.

The private handoff is 52 bytes, consisting of FDI1, 24 capacity bytes and 24 damage bytes. A one-use filename ties it to the launch. The launcher checks the signature, size, ranges and game result and discards the handoff. A cancelled or incomplete flight consumes no campaign event. A lost aircraft receives no repair estimate. There is no new stock save format.

### Verification

A controlled test used a forward gate and an attacking MiG-21. Only the attacker's initial position and speed varied between the twelve cases. The first pass recorded independent samples every ten emulator steps and preserved the original outcome. The second pass replayed each mission through the compiled host. Every case produced the same per-system result and a byte-for-byte match of the simulator report. Four runs started in original video mode and eight in enhanced mode. These are controlled simulator tests, separate from a complete human playthrough.

See [the twelve results](inspection-results.csv), [the host reader](../../scenery/inspection.h), [the launch and report interface](../../windows/StudioFlight.cs), [the cost rules](../../studio/squadron.js) and [the campaign format](campaign-progression.md).

Run `node tests/squadron.mjs` to exercise grading, low funds, deferral, duplicate results and saved events. The Windows integration checks cover malformed readings and loss outcomes. The browser checks passed a heavy hit, a light hit, a clean sortie, deferred payment, reopening a saved log and manual fallback.
