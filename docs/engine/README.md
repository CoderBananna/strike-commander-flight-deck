# Strike Commander engine field notes

We ran and inspected our own copies of the DOS game. These notes cover the parts we could test and explain how to repeat the experiments. We don’t know the original variable names, C++ types or what the designers intended. We picked names like `pilot` ourselves. If you find a counterexample, please send it with the executable hash, mission and keystrokes.

| Start here | What you can reproduce |
|---|---|
| [Flight executable and objects](#locating-the-flight-code) | Translate an MZ address and walk the live aircraft and weapon lists |
| [Who flew the MiG?](https://github.com/CoderBananna/strike-commander-flight-deck/blob/main/docs/engine/history/network/README.md) | Follow `NETWORK` through pilot selection in both editions and compare two aircraft on one keyboard |
| [Saves and mission handoff](saves.md) | Identify campaign records, inventory, funds and mission results |
| [Radio calls through the grips](grip-radio.md) | Distinguish a cached voice from a playing call and check a Studio recording |
| [Flare and chaff counters](countermeasures.md) | Follow F-16 and F-22 stores and observe a confirmed release |
| [Frame clock, terrain and DRW](graphics.md) | Locate a terrain triangle before sorting, then identify the same command while drawing |
| [Foreground and cameras](foreground.md) | Follow both drawing pages, read projected triangles and handle the external camera |
| [Terrain materials and buildings](materials.md) | Identify the terrain diagonal, texture archive, map placements, model faces and UV coordinates |
| [Launch and map selection](launch.md) | Follow the active map between practice, campaign and instant action |
| [Renderer performance](rendering.md) | Separate camera delays from drawing time and compare single-threaded and parallel rendering |
| [Paired shot experiments](testing.md) | Compare changes to grid size, elapsed time, DOSBox accounting and a second renderer |
| [Read-only field checker](inspect_sc.py) | Inspect your own files locally with Python 3.10 or newer |

## Studio and campaign research

| Start with | What you can check |
|---|---|
| [Asset Studio](asset-studio.md) | TRE locations, model levels, texture mapping, sprites and editable terrain |
| [Mission scripting](mission-scripting.md) | Building a mission, scheduling arrivals and firing a radio event once |
| [Briefings](briefings.md) | Map coordinates, local narration and result-driven debriefs |
| [Campaign progression](campaign-progression.md) | How the original scenes branch and how Southwind selects a flight |
| [In-flight inspection](in-flight-inspection.md) | How the damage record survives teardown, with [observations](inspection-results.csv) |
| [NeoSC companion](neosc-companion.md) | Current installation boundary and input limitations |
| [Original feasibility study](librealspace-feasibility.md) | Earlier design options for the separate engine |

The Studio examples contain editable instructions. Supply your own disc to run the read-only checks. From the project root, run `node tests/studio.mjs /path/to/SC.DAT` and `node tests/campaign-flow.mjs /path/to/SC.DAT`. A prepared CD.ISO works too. The routing and accounting tests run without game data with `node tests/campaign.mjs` and `node tests/squadron.mjs`.

### Repeating the cockpit camera pass

The trailer uses the CD flight engine and the [Intercept scenario](../../studio/Intercept.json). In the enhanced DOSBox host a test frame counts one call to retro_run. The video callback runs at about 70.087 Hz in this test. The flight engine can submit fewer distinct views. Recording only distinct frames and assuming 30 fps will change the timing of a pan. Keep each completed view until its successor arrives and preserve the 4:3 display aspect of the 1280 × 800 buffer.

We selected the Sidewinder (W at host frame 1350), selected the MiG (T at 1400), requested single target track (K at 1440), enabled cockpit eye tracking (Y at 1500) and returned to the forward view (F1 at 1950). Each key was released after six host frames. These are capture timings for our test profile. They are not simulation ticks or universal offsets. The radar track and the camera lock are separate controls. Starting the sequence during the automatic external view can miss the cockpit inputs.

## Locating the flight code

The tested CD game enters the simulator with a mission description and writes results for the campaign program when it exits. Inspect `STRIKE.EXE` while flying. The front end, game setup and Flight Deck's mission launcher are separate contexts. An address that works in flight can point to something entirely different at a menu.

All hashes below are SHA-256 over the executable file. The floppy reference was run separately. The launcher's equipment choice does not change editions.

| File | Digest |
|---|---|
| Steam CD original | `883270cd0038fe571376202233b8abf5efb77889e27f4f0caf97dfab7e529cb5` |
| Flight Deck standard CD, 1.6.2 | `a29d8fbcac61436eb4b67b430886122db74cb63568790f99aa4b49d0c05d7c7f` |
| Floppy F1.4 reference | `58bd96d70641ff894535125b48f4de8821d7a1f6367059227634adac4d68a22e` |

**Address convention** — Hexadecimal code addresses in these pages are file offsets in the **standard Flight Deck CD** image unless labelled otherwise. Numbers prefixed with DS refer to offsets in the live flight data segment. Save offsets are decimal. Most fields use little-endian byte order. The game mixes 16-bit addressing with 32-bit arithmetic and segment overrides. Use 16-bit x86 decoding and honour operand and address size prefixes.

The tested file is 745,920 bytes. Its MZ header has 0x780 paragraphs, 7,547 relocation entries starting at 0x3E, 978 pages and 416 bytes on the last page. The declared MZ extent is 0x7A3A0. File data continues to 0xB61C0. Keep this trailing data when making a private test copy. Treat its mapping separately until verified.

1. For an unrelocated far call in the load module, compute `header_paragraphs * 16 + segment * 16 + offset`. At 0x3A6B5 the on-disk target 2DD2:08AF gives 0x35DCF.
2. In the lab, the loaded address corresponding to that target was physical 0x3131F. The measured displacement was −0x4AB0. The start of static data at file 0x746C0 therefore mapped to guest physical 0x6FC10. A loaded real-mode far pointer already includes relocation. Translate it directly as `segment * 16 + offset`.
3. Find the load address again after each launch. Look for a distinctive run of instructions without relocated words, then confirm the call target, DS and surrounding data independently. Check that DS+0x5092 refers to a current aircraft. The harness used a signature around file 0xDE44 and cross-checked the live terrain descriptor.
4. Keep original CD and patched symbols separate. [The installer](../../SC-Deck/flight.py) reads the original relocation table against a 0x8200-byte header, adjusts selected relocation records and applies a delta. Treat every address as version-specific. We have no independent confirmation for other releases or loader layouts.

## A live flight snapshot

Pause the CPU before sampling linked structures. A 64 KiB snapshot of DS is sufficient for the basic list walk. To follow pilot or damage data you also need the extended memory region from the same instant.

| Field | Observation |
|---|---|
| DS+0x5092 | Near offset of player aircraft |
| DS+0x5713 | First list node. Word at node+9 links nodes, word at node+11 starts that node's objects |
| object+0, +2 | Word used for class identification, then next object in this list |
| object+0x0E | Resource reference. A model name appeared at +43 decimal in the resolved record |
| object+0x12 | Three signed 32-bit positions. Divide each by 256 to get world units |
| aircraft+0x50, +0x51 | Side byte, then a near reference to movement state. A three-component velocity was observed at movement+8 |
| aircraft+0x55, +0x5E | References to pilot and body respectively |
| missile+0x55, +0x57 | Near offsets for current target and owner respectively. The same bytes have different meanings on aircraft |

The working class words are 0x25F6 for aircraft, 0x2842 for a missile and 0x1B4A for the decoy marker in these tests. Follow each chain to zero with a visited set, bounds checks and a hard limit. The same offset can be reused after an object disappears. Confirm the owner and class each time.

For the three extended record references above, the harness resolved the two words at the reference as `0x108000 + low + 16 * high` in the captured guest memory. This bias was specific to the observed layout. Check the model name, pilot backlink and position before trusting a new capture. Do not add it to normal real-mode code pointers.

### Separating contact, awareness and damage

In the sampled CD pilots the byte at +0xB1 was used as a skill indicator. The word at +0xD2 pointed back to the aircraft, +0xE0 supplied a timing sample and +0x1EC was compared to the missile's near offset for our awareness test. A match proves that reference was present at sampling time. It cannot tell us whether the pilot started a particular manoeuvre or whether a brief reference came and went between samples.

For each shot, record the first target and trace subsequent changes. A pilot can react while the weapon stays locked. A weapon can change target without destroying anything. The harness sampled the body before and after, summing positive byte changes in the range +23 through +45 decimal as a **damage indicator**. We have no complete field-by-field interpretation of that range. Use the player's debrief result to score kills. See the [earlier mission and manoeuvre comparisons](../../results/README.md) for separate tests of the pilot selector.

## Using the checker

Run these commands from this directory with copies of your own files. The checker uses the Python standard library, opens files for reading and omits pilot names by default.

```text
python inspect_sc.py STRIKE.EXE
python inspect_sc.py PILOT.SAV
python inspect_sc.py PILOT.TO1
python inspect_sc.py ARENA.PAK
python inspect_sc.py MISN2OP.IFF
```

Share the offsets, hashes and aggregate observations. Keep game files, disc data, memory dumps and personal saves local. These notes describe the test setup and results. No graphics experiment is enabled by reading them.
