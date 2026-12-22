# From the terrain grid to the screen

[Address conventions](README.md#locating-the-flight-code) · [Paired results](testing.md)

These offsets were investigated on the standard patched CD simulator. An address with a DS prefix is a data offset. Other hexadecimal code addresses are file offsets unless explicitly marked as guest physical addresses. Treat the labels below as descriptions of observed behaviour.

## Keep three clocks separate

The harness counts calls to the emulator, the simulator advances an update counter, and the game's profiling code records intervals. These can all advance at different rates. A single frame of video can also repeat. In particular, reducing the time charged to one drawing block can change the time of an input, the next decision or a later random draw. Matching a median frame interval cannot establish identical simulation history.

| Data | Use in the laboratory |
|---|---|
| DS+0x323D | Word used to identify simulation updates. Account for wrap |
| DS+0x3233, +0x323F | Elapsed-time and speed-related values under investigation |
| DS+0x510F | Intelligence byte. 0 Ace, 1 Veteran, 2 Rookie in the tested configurations |
| DS+0x197C | Terrain-related switch observed during rendering. Avoid treating it as a standalone distance control |
| DS+0x581A, +0x581E, +0x5822, +0x5826, +0x582A, +0x582E | Six 32-bit stamps defining adjacent SKY, PER, SRT, DRW and SLM intervals |

The profiling code near 0x545FD–0x5464D uses the outer stamps for RND. Near 0x547A6–0x547C9 there are more detailed differences, including MISN (0x5876→0x587A), Ter (0x5882→0x5886), Per (0x588A→0x588E) and Clip (0x588E→0x5892). The broad PER stage includes terrain work. Treat nested intervals as overlapping. The SLM interval includes multiple calls after the drawing list, so its name alone cannot establish the cost of a page flip.

## Frame path

| File location | Observation and useful breakpoint |
|---|---|
| 0x30E7C–0x30F45 | Frame orchestration and profiler writes |
| 0x30ECA | Resets the list via 0x30157. Check DS+0x5164 here |
| 0x30ED4 | Scene construction call. Terrain is built before sorting |
| 0x3A6B5 | Far call to 0x35DCF. In this lab the entry and return were guest 0x3131F and 0x35C0A |
| 0x37568 | Terrain worker. The near descriptor argument at entry SP+4 is at BP+6 after the prologue |
| 0x30EEC | Invokes the sort at 0x30213. The command has a signed depth field at +2 |
| 0x30F02 | Calls 2895:0024, raw 0x30174, the dispatch loop labelled DRW |
| 0x30198 | Indirect far call through the dispatch table. Return at 0x3019A. In the measured layout this return is guest 0x2B6EA |
| 0x30F07–0x30F41 | DRW ends, more drawing and presentation follow. Observe the return at 0x30F3D to capture the completed buffer |

The list has a word capacity at DS+0x5162, a word count at DS+0x5164 and a far pointer at DS+0x5166. Each list entry is a four-byte far pointer to a command. Sorting reorders entries. The command's first word selects a DS location containing its far handler address. It does not uniquely identify terrain. Other scene elements can use the same handler.

### Finding the extra ring

1. In the tested ARENA and MAURITAN packs the ELEV chunk starts at file 0x50. It has a big-endian payload length of 138, followed by three 46-byte records. Their first little-endian words are 15, 15, 15. Spacings at +2 are 1,000, 2,000 and 4,000. The 32-bit fields at +8 read 6,000, 12,000 and 24,000. Changing the first width alone gave the 17 experiment. Leave the other two records and distance fields alone when replicating it.
2. Check the **live** descriptor after staging the mission. A per-mission copy can supersede a modified pack. Observed descriptor offsets include spacing +0x09, width +0x11, point base +0x25, triangle count +0x2D, triangle base +0x2F and signed origin terms +0x3F and +0x41.
3. The 17×17 point array has 289 records of 21 bytes. Its 16×16 cells give 512 source triangles of 22 bytes, compared with 392 at width 15. Those 120 extra source triangles are different from the 64 extra points. Visibility, clipping and fan splitting change the number actually submitted.
4. At 0x39458, before rejection or submission, BP−0x576 holds the current triangle offset in GS. Subtract the descriptor's triangle base, check alignment to 22 and bound the index. For each word at triangle+2, +4 and +6, subtract the point base. Require a multiple of 21 in range. Divide by 21, then divide by 17 for row and take the remainder for column. Mark the source as an edge if any vertex has row or column 0 or 16.
5. Store this classification provisionally against the **next** list slot. A rejected candidate can be overwritten. The actual list append is at 0x39638–0x39660. At terrain return take only the newly committed range, resolve the full far pointers and associate them with this pass. After sorting, follow the pointer, never its old slot.
6. At handler entry verify the original list pass, return address, stack and command pointer. Observe the direct DRW invocation once. A nested call to shared setup code must not be counted again. Stop at the matching return on the same stack, suspending across interrupts. Discard stale or unknown entries. Log all exclusions.

| Dispatch word | File target | Lab guest target | Observed distinction |
|---|---|---|---|
| 0x1846 | 0x3974F | 0x34C9F | Common triangle setup and basic path |
| 0x195C | 0x397D7 | 0x34D27 | Calls common code and reads extra 16-bit fields from +0x18 |
| 0x1958 | 0x39867 | 0x34DB7 | Calls common code and reads additional 32-bit fields including +0x27 and +0x2B |

A basic projected record starts with the dispatch word and depth, then three six-byte vertex groups at +6, +12 and +18. Each group contains two signed screen coordinates and a 16-bit attribute whose high byte behaved like a shade. Record tails differ. The first two handlers alone missed submissions in 26 of the 147 trials. This is why we retained a counter for unknown command types.

At a stationary Arizona runway checkpoint (8X, update 228) the 17-wide pass submitted 48 commands. Removing the 11 marked commands left the same multiset of first 24 command bytes as the 37 from width 15. The corresponding 1A check gave 56 minus 2, matching 54. These are two positive controls for the classifier. Other updates differed. A grid change can also alter the centre, clipping, shading, sort and timing of **retained** triangles.

## A separate renderer using the live camera

The first height layer in the tested packs can be decoded as an 18×18 array of tiles. Each tile has 20×20 six-byte point records. The first word supplied elevation in the tested landscapes. The archive tables use the low 24 bits of little-endian offsets. The test decoder followed the level-one subarchive and then 324 tile entries. Each compressed tile starts with the expected output size. The observed LZW stream reads low bits first, starts at 9 bits, resets on 256, ends on 257 and grows to 12 bits. Require a decoded length of 2,400 bytes per tile. Validate offsets and lengths on any other input.

The observed camera block starts at DS+0x4FC0. Read two signed 16-bit centre coordinates, then fourteen signed 32-bit values in order. These are horizontal and vertical focal lengths, camera X/Y/Z and three rows of three coefficients. Divide the 32-bit values by 256. The four words at DS+0x5000 gave the clip rectangle. The position and matrix loads around 0x37624–0x3764C and the projection code around 0x3843D–0x3846B provide cross-checks.

```text
world = ((column - 180) * 1000, (180 - row) * 1000, elevation)
right, forward, up = matrix * (world - camera)
screen_x = centre_x + focal_x * right / forward
screen_y = centre_y - focal_y * up / forward
```

Project only in front of the camera. The experiment used positive depth, bounds and row-length checks and rejected triangles crossing its depth limits. It used a 41-cell radius with a radial cut near 41,600 world units. This is an experimental search limit. It does not measure the distance at which every surface is visible. At 8X the camera was approximately (−130584, 126362, 2087), looking along positive X. A height of 3,000 at column 56, row 52 projected near (102, 19). A second artificial point at (62, 54), height 3,800, lay beyond both native test grids.

The initial experiment sampled the indexed 320×200 surface at guest physical 0x188000. [Later measurements](foreground.md#which-page-contains-the-picture) found an alternating page at 0x198000. Resolve the active mapping for each view. Capture its indices and the camera at DRW entry, sample the indices again after DRW, and again after presentation. The prototype lets the host fill only indices 240–255 that remained identical through all three samples, inside the view. It expands the six-bit DAC components and rasterizes distant geometry with a reciprocal-depth buffer at 1280×800. The original near scene and instruments retain their source detail. The game still runs grid 15. The host returns no pixels, timing or collision data to the game.

These addresses, palette assumptions and map coordinates require independent checks for other missions, video modes and loaders. The mask can miss surfaces or misidentify pixels that return to their starting index. In-flight scene completion and video output also run at different instants. A usable frontend must retire old snapshots on viewpoint or menu changes and fall back to native output if synchronisation fails.
