# Terrain distance and shot repeatability

[Engine notes](README.md) · [Drawing stages](graphics.md) · [147 paired rows](shots.csv) · [Campaign input plan](../../tests/cases.json)

We tried two ways to draw more distant terrain in a separate DOSBox installation. We compared each flight with standard Flight Deck 1.6.2 to find out whether the extra drawing affected the simulation. These experiments left the released launcher and the player’s campaign untouched.

## Results

Our baseline for the graphics tests was the patched CD game with a grid width of 15. It scored 84 kills against 89 in the separate floppy F1.4 run. We checked each shot because a new hit and a new miss would cancel each other out in the totals.

| CD configuration | Kills | Kill credit matches / 147 | Event matches / 147 | Sampled track matches / 147 |
|---|---:|---:|---:|---:|
| Uncompensated grid 17 | 67 | 108 | 84 | 0 |
| Grid 17, game clock experiment | 55 | 102 | 77 | 0 |
| Grid 17, DOSBox terrain construction credit | 68 | 101 | 86 | 0 |
| Grid 17, construction plus selected DRW calls | 74 | 109 | 92 | 0 |
| Grid 15, separate host terrain | 84 | 147 | 147 | 147 |

| Suite | Difficulty | Standard kills | DRW kills | DRW credit matches | Host track matches |
|---|---|---:|---:|---:|---:|
| Training | Rookie | 27 | 23 | 26/32 | 32/32 |
| Training | Veteran | 25 | 22 | 23/32 | 32/32 |
| Training | Ace | 14 | 14 | 24/32 | 32/32 |
| Mission 1A | Rookie | 6 | 5 | 12/17 | 17/17 |
| Mission 1A | Veteran | 6 | 5 | 12/17 | 17/17 |
| Mission 1A | Ace | 6 | 5 | 12/17 | 17/17 |

The DRW approach recovered 13 credit matches and lost five relative to the earlier emulator adjustment. The opening mission improved from 27 to 36 matches out of 51. Training dropped from 74 to 73 out of 96. Against F1.4 the DRW variant matched 92 credits out of 147. The separate renderer kept the CD behaviour, including its differences from the floppy game.

### Why DRW was insufficient

The DOSBox test was based on [libretro/dosbox-core at d38fcb5](https://github.com/libretro/dosbox-core/tree/d38fcb5013e4dca8d119a9786279cf41465757f2). We used the dynamic x86 core, fixed 26,500 cycles for the CD profile and live timing. The reference floppy profile ran at 25,000. No timing trace was injected.

The construction experiment returns 64/289 of measured terrain generation cycles to the emulated CPU budget with an integer remainder. This is a point-count estimate. The new variant also credits the measured cost of the outer triangle handlers during [DRW](graphics.md#finding-the-extra-ring). It excludes nested interrupts, other scene objects, retained triangles and sorting. The extra work still costs real host time.

On the first run 19,693 commands in 26 training cases used an unrecognised handler. We identified dispatch word 0x1958, added the handler, then repeated **all 26** affected cases. The other 121 had no unknowns. The rerun criterion was the handler counter, independent of score. The CSV includes the initial credit and rerun flag. On the resulting 147 cases we classified 11,626,939 terrain submissions. All 2,735,248 tagged callbacks returned, including 18,529 outer calls through the third handler. The measured drawing credit totalled 4,006,986,043 cycles.

The median training launch difference fell to zero. Only 69 of 96 training launch samples were actually equal. In mission 1A the median was eight ticks early. Veteran shot 5 fired at 2,035 instead of 2,044 and had no initial target. Shot 13 fired at 2,028 instead of 2,037 and selected MiG C instead of the C-130. The experiment isolates part of the workload. It cannot reproduce the original schedule of all retained work.

### Drawing outside the simulated machine

The other variant keeps the standard terrain data, grid and executable, and assigns zero cycle credit. A DOSBox observer snapshots the live camera, indexed surface, sky eligibility and palette. A host rasterizer projects additional terrain into a separate 1280×800 buffer without writing game memory. Its input is the map belonging to that mission. Output is confined to eligible sky pixels. A separate offline lighting experiment uses smoothed vertex lighting and fades distant edges. The shot results describe the first renderer.

The host consumed 181,629 snapshots. 163,113 changed at least one depth sample. There were 57 gaps in the pass numbering and 0 invalid views. The renderer reads the most recent completed view after an emulator step. A gap measures missing intermediate pass numbers, not a proven display stutter. The difference is larger if we include trailing DRW calls with no matching handoff. We saw 190,100 DRW entries in total. In a YF-23 test (Veteran training shot 20), DRW continued through an external view of a burning aircraft. The observer saw 740 DRW entries and 345 final handoffs. These counters refer to different stages.

### Follow-up on frame handoff

A four-slot queue tested on six selected runs drained every observed final handoff without overruns. It cannot create a handoff for a view that bypasses our hook. We therefore compared the current 320×200 video against recent indexed frames expanded with the captured palette. A strict version required all 64,000 pixels to match. A second version accepted up to 960 differences and copied the live video unchanged for each differing source pixel, even inside the original sky mask. Both versions used native video when no candidate qualified.

In four paired follow-ups, the second check admitted 4,817 frame samples compared with 2,448 under exact matching. Across the three external-view windows at emulator frames 3,550–3,850 it admitted zero of 903 samples. In the cockpit control (Ace training shot 3), it admitted 301 of 301 in that window. All four track digests matched the reference again. These are repeated video samples, including duplicates. This is a fallback study, not the configuration that ran the full suite. We have not established that switching between views is visually seamless.

The unchanged native scene still contains 320×200 detail. The added surface does not extend collision, enemy detection, terrain following or target range. We tested natural landscapes, a known peak in the outer ring and another beyond both grids. The visual gain depended strongly on altitude and heading. We compared both lighting variants against the original indexed surfaces in 28 captures and found no differences outside the masks. This only verifies the mask rule on those captures.

### Controls and remaining limitations

A separate two-axis gameport run compared a baseline DOSBox core with the observing core. The run used the project's [steering filter](../../windows/input/steering.h), its pitch calibration and identical timed commands for right and left bank, pull and push, neutral returns and diagonal input. Across 822 samples the input, simulation counter, player position and camera matrix agreed. The original standalone steering replay tests also passed.

These tests ran in a headless lab. The physical Steam controller path, hotplug, desktop or Steam Deck presentation, audio pacing, overlays, screen transitions and sustained play remain unverified. Avoid carrying the last flight snapshot into a menu. A release needs a safe fallback to native output when the active map, palette or view is uncertain.

## Follow-up on foreground rendering

[The next experiment](foreground.md) followed both drawing pages and the external return path. It repeated all 147 cases with foreground geometry and ran separate camera tests. The earlier coverage limits above describe the first renderer.

## Reading the data

- Each difficulty has 32 training launches and 17 opening escort launches. The first 12 training cases use the F-18, followed by ten more airframes with two shots each. Training uses AIM-120 and AIM-9M. Mission 1A uses AIM-9J at the initial merge and in 16 controlled approaches. [The earlier methods](../../results/README.md) explain how the player was placed. The settings are paired regression cases. The opening pilots shared a skill value, so the 51 campaign rows do not represent 51 independent encounters.
- We reused the archived controls and ran new DRW and host suites. Each trial checked the simulator hash, mission pack, live width, selected difficulty, weapon and launch completion. One credit means the player received a kill. Zero includes a miss, a lost lock and a hit without a kill.
- The CSV names the builds `fp` (floppy), `standard`, `wide`, `clock`, `generation`, `drw` and `host`. Match columns use standard Flight Deck as the reference. The label `None` describes no initial target. Empty input columns do not apply to that suite. Tick values come from the same sampling point within a suite. Avoid comparing clock origins across suites.
- Event matches add awareness and decoy markers in training, or target, retention and awareness in 1A. Track matches compare SHA-256 digests of identically serialized sample arrays. Training samples include the frame index, pilot tick, current target, opponent type and both positions. Campaign samples include frame, tick, target, distance, awareness, target class and missile position. Matching samples do not establish equality between samples or of all memory.
- `host_exact` compares the original control record fields except wall time. It includes the recorded track digest and damage digest. The data records here are summaries. The original game, raw dumps and campaign profiles are excluded.
