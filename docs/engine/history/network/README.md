# Who flew the MiG?

[Read the story on Flight Deck](https://coderbananna.github.io/strike-commander-flight-deck/hidden-history.html#network)

Both the F1.4 floppy and English CD copies of *Strike Commander* recognise a pilot called `NETWORK`. We followed that name to the bit of code that creates the pilot. It gets the number 3 and only has instructions for 1 and 2. The aircraft ends up with an empty pilot slot.

We tested the pilot code from both editions in isolation. We flew the test missions in the original CD simulator only. We found no way for another PC to take control of the aircraft. How far Origin got with any other build is still an open question.

## The attack order

In *Silent Relay*, a mission we made for Flight Deck, a MiG-21 has orders to attack a Hercules. We changed the MiG pilot’s name in a private copy of the mission.

| MiG pilot | Attack order | What happened |
|---|---|---|
| `MIG-21R` | Yes | The clock advanced and the MiG flew towards the Hercules. |
| `NETWORK` | Yes | The game built the MiG but the mission clock was still at zero after 3,600 emulator frames. A second run stalled in the same place. |
| `NETWORK` | No | The clock advanced. The MiG rolled and moved nearly two kilometres without a pilot. |
| `MIG-21R` | No | The MiG retained its computer pilot. The clock advanced. |

[Compare the aircraft lists, positions and mission clock](mission-runs.csv). The frame count belongs to the emulator. The mission clock belongs to the game. You can have one ticking away quite happily while the other sits at zero.

In the repeat of the stalled flight we checked the DOS stack at frame 800. The object list identified the MiG as `9C72` and the Hercules as `990A`. The stack still held the following values in hex.

| Saved value | What it tells us |
|---|---|
| Return address `4F3F:2167` | Back to file offset `56A07`, just after the order dispatch |
| Aircraft `9C72`, order `A7`, target `990A` | The MiG was being told to attack the Hercules |
| Return address `3B75:055D` | Back to file offset `4115D`, just after the call to the pilot |
| Pilot `0000:0000` | There was nobody to pass the order to |

The first call uses aircraft method offset `+88`. That method reads the pilot at `+55` and calls its method at `+10` without checking the pointer. Other code, including the checks at `406FC`, `40741`, `4076B` and `407A1`, allows for an empty slot. The stack and the change in behaviour when we removed that one order give us a good explanation for the stall. We didn’t trace every instruction after the call.

With the order removed, the MiG went from (−61,700, 108,000, 4,250) at frame 650 to (−62,052, 109,901, 4,253) at frame 2,000. That’s about 1,933 metres between the two positions. The pilot pointer was empty at every sample. [Here’s the view from the F-16 at frame 2,000](without-order.png). We had to read the aircraft list to see what the MiG was up to.

We also tried giving the Hercules the `NETWORK` slot, leaving the MiG’s pilot and orders alone. The Hercules moved and the clock reached 188 by frame 1,200. An empty pilot slot on its own wasn’t enough to stop the mission.

### Why the capitals matter

With lower-case `network`, the game tried to load an ordinary pilot profile. DOS displayed the filename in capitals. A second made-up name, `SAMPLE`, gave the same error for `SAMPLE.IFF`. The upper-case `NETWORK` took the special path.

![The CD simulator reports error 1911 for NETWORK.IFF and signs off with “You’ve won this time...”](lowercase.png)

## One keyboard

We left the F-16 labelled `PLAYER`, gave the MiG the same name and removed its attack order. The cockpit stayed with the F-16. **Both aircraft responded to the same arrow key.**

We recorded the two aircraft from mission tick 45 to 158 inclusive. At tick 60 we held the left arrow, held the right arrow or left the keyboard alone, one flight at a time. Here’s a sample from tick 100.

| Aircraft and pilot | Left | No key | Right |
|---|---:|---:|---:|
| F-16 with the MiG also set to `PLAYER` | +158 | 0 | −118 |
| MiG with `PLAYER` | +50 | 0 | −49 |
| MiG with its usual `MIG-21R` pilot | −47 | −46 | −46 |
| MiG with `NETWORK` | +83 | +122 | +61 |

Those numbers are one component of each aircraft’s orientation, recorded as `m02`. The game uses a scale of 256. They aren’t degrees. The pilotless MiG was already rolling at tick 50, before we touched the controls.

![The MiG assigned to PLAYER banks in opposite directions with the arrow keys. Its usual pilot flies much the same course each time. The pilotless MiG is already rolling before the keypress.](roll.svg)

[All 2,736 aircraft readings](flight-traces.csv) include the full 3 × 3 orientation matrix at aircraft offset `+2C`, raw positions, object IDs, pilot presence and both clocks. Run 2 repeats the three flights with both aircraft labelled `PLAYER`. The two runs matched on all 684 samples, including positions. This is one set of local controls driving two aircraft. We didn’t establish independent control by two pilots.

## The South Africa mission

[The cast list survey](cast-lists.csv) covers 49 floppy F1.4 files, 49 original CD files and 31 *Tactical Operations* files in the version 5 format. These include templates and missions that appear in both editions, so counting the files won’t give you the number of different missions you can fly.

* The 129 files contain 3,194 cast entries and 3,102 object records. Each file has exactly one object referring to `PLAYER`. None of the cast entries says `NETWORK`.
* In `MISN-B2.IFF`, cast slots 0 and 6 both say `PLAYER`. Object 5, an F-16, uses slot 6. No object uses slot 0. The other F-16, object 6, uses slot 12, `BASELINE`. We counted from zero.
* Three older CD examples, `BASIC.IFF`, `GAME.IFF` and `LAND.IFF`, have eight-byte names. We checked their cast lists separately and left them out of the version 5 totals.

For version 5, split `CAST` into nine-byte names and `PART` into 62-byte records. The game takes the low byte of the first word of each record as the cast index. The survey gives a SHA-256 for each mission file inside its archive.

## Checking your own copy

The [pilot test](check_pilots.py) reads a local `STRIKE.EXE` and checks its SHA-256 before running the relevant routines in a 16-bit emulator. It recognises the two builds listed in the script. We used Python 3.13 and Unicorn 2.1.4.

```sh
python -m pip install unicorn==2.1.4
python check_pilots.py "path/to/STRIKE.EXE"
```

You can pass a second executable as another argument. [Our 18 results](pilot-checks.csv) cover nine labels in each build. The comparison stops at a zero byte or after eight bytes. `NETWORKX` gets 1, while `NETWORK` followed by a zero and an X gets 3.

| Pilot name | Role | Floppy allocation | CD allocation |
|---|---|---:|---:|
| Ordinary name | 1 | 654 bytes | 505 bytes |
| `PLAYER` | 2 | 189 bytes | 190 bytes |
| `NETWORK` | 3 | None | None |

The sizes are the single allocation request we observed for the pilot. The test supplies a cast list, a cached jet model, an aircraft and scratch memory. It runs the original name lookup, comparisons, role write, pilot selection and final store. It substitutes for the model search, most aircraft setup and calls to other subsystems during pilot initialisation. We start the pilot slot with a non-zero marker so we can tell the difference between leaving it alone and writing zero. The script doesn’t start a flight or change your game files.

### File offsets

These are hexadecimal offsets from the start of each `STRIKE.EXE`, including the DOS header. The labels are ours. We don’t have Origin’s source code.

| Operation | Floppy F1.4 | CD |
|---|---|---|
| `NETWORK` string | `78498` | `77DAA` |
| Copy cast index to participant +1B | `B410B` | `B2F4B` |
| Resolve nine-byte cast slot | `5AA5F` | `56BE5` |
| Compare PLAYER | `5B17E` | `57304` |
| Compare NETWORK / select 3 | `5B1A3 / 5B1C4` | `57329 / 5734A` |
| Store role at model +34 | `409B7` | `3BB40` |
| Jet calls prototype / stores pilot at +55 | `A70DC / A70EB` | `A5F2C / A5F3B` |
| Model getter / pilot constructor | `3FAF4 / 1A94E` | `3AC7D / 14052` |
| Read role / return path for 3 | `1A96A / 1ABAA` | `1406E / 14277` |
| Order dispatch / pilot call | `5A87D / 46237` | `56A03 / 4115A` |

In the CD build both comparisons use the routine at `B299`. The pilot constructor starts with an empty return pointer. Roles 1 and 2 take separate allocation paths. Role 3 skips both and returns that empty pointer.

### Full flight setup

We booted the original CD executable through the lab’s DOS sortie helper in an offline DOSBox Libretro session at 26,500 fixed cycles. We used a private disc image with the test version of *Silent Relay* in the 1A slot. We left the flight executable unchanged.

The MiG and the Hercules used cast indices 4 and 5. The attack instruction in `PROG` was `A7 05 00 00`. To remove the order we changed the update script index in `PART` record 4 at byte offset `+38` hex from 5 to `FFFF`. We left the program itself alone. To interpret the mission data, see [mission scripting](../../mission-scripting.md) and [the live aircraft list](../../README.md#locating-the-flight-code).

## Where the trail ends

We looked for the usual ways a DOS game could talk to another PC. Neither simulator contains the direct [NetBIOS INT 5C](https://delorie.com/djgpp/doc/rbinter/id/15/64.html) or [IPX INT 7A](https://www.delorie.com/djgpp/doc/rbinter/id/80/78.html) byte pairs. None of the six CD INT 2F sites requests [IPX function 7A00](https://delorie.com/djgpp/doc/rbinter/id/45/49.html). They use [memory](https://delorie.com/djgpp/doc/rbinter/ix/2F/43.html) and [CD-ROM](https://delorie.com/djgpp/doc/rbinter/ix/2F/15.html) functions. What looks like a [serial INT 14](https://www.stanislavs.org/helppc/int_14.html) at CD offset `2BF17` is part of a `PUSH` instruction. We didn’t find a direct load of the usual four serial base ports into DX either.

The floppy `SC.EXE` warning about a network driver concerns switching memory modes. The references to packets in `MKTERR.EXE` sit among messages about buffers and writing files. These checks cannot rule out an external driver, indirect calls or an earlier development build.

The crew at [*PC Games Plus*, August 1994](https://gallery.ultimacodex.com/files/2012/05/PC-Games-Plus-1994-August-Extras.jpg) floated the idea of *Net Strike Commander* in the lower left of the news page. It was their speculation. We haven’t found an announcement from Origin in that article.

Thanks to Rémi Léonard and the [Strike Commander RE contributors](https://github.com/remileonard/strike_commander_re/blob/main/analysis/DATA_MODEL.md) for documenting the cast format, role numbers and aircraft fields. The allocation tests, mission survey and flight comparisons here were run independently for Flight Deck.
