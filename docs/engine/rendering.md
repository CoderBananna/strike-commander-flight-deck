# Timing the external camera renderer

R4 is a Windows CPU rendering experiment using the [R3 terrain and structure formats](materials.md). It reads the completed scene from the same DOSBox observer as R3. This note describes the host renderer. The original DOS program still projects and sorts its own geometry, drives the weapons and advances the simulation clock.

## Separating a slow draw from a camera cut

A training replay produced 345 cockpit views followed by 380 automatic external views. The last cockpit scene arrived at refresh 3,197 and the first automatic external scene at 3,242. Both renderers saw a gap of 45 refreshes, about 0.64 seconds at 70.087 Hz. The host kept the previous image while the underlying picture remained unchanged. A stopwatch around the renderer will never include the wait for the game to submit the next view.

The automatic camera used the alternate return path described in [Foreground and cameras](foreground.md). The F6 and F2 sequences in the mission tests kept the primary path. Their centre Y changed to 100. That coordinate is also used by other views, including some introductory scenes. Select manual-camera captures by the recorded key window as well as the projection data. A count of alternate returns alone will miss these views.

## Work that can move to other CPU cores

The renderer receives a 483,448-byte scene record with a 320 × 200 source image. The destination is 1280 × 800. Build a single immutable job description per record. Keep the terrain, loaded materials, camera, source pixel colours, native owners and palette stable for the entire call. The host can process multiple regions of one image concurrently. The current scratch buffers are shared between calls, so it accepts only one frame at a time.

1. Project the far terrain once. Keep R3's search radius of 41 cells, 41,600-unit cutoff, fog and texture filtering. Precompute the last eligible sky row for each source column. Discard a face only when its bounds cannot reach an eligible output row.
2. Divide the output into strips of 24 rows, aligned with the four output rows per source pixel. The last of 34 strips has eight rows. Bin each triangle into every strip its bounds intersect. Preserve insertion order for the native painter and depth-test order for distant terrain. Splitting the list of faces between writers to a shared surface would lose that ordering.
3. Give each strip exclusive output, depth, foreground owner and counter ranges. A worker reads adjacent source rows for interpolation, even outside its own strip. All of those inputs are read-only. The caller participates in draining a shared work index. Join all outstanding workers and reduce the counters before returning.
4. Compute the RGB components together with SSE2. Retain the original order of operations and disable floating-point contraction. Use the fast path for a complete 4 × 4 ground block only after checking the ownership of all 16 samples. Mixed edges still use R3's overlay and foreground rules. Even a uniform ground block must write its colour because an earlier pass may already have touched that location.
5. Run the unchanged structure pass after the join. The distant-building preview can draw static records that no longer match mission state. Leave it optional.

## Paired timing results

| Captured sequence | Scenes | R3 median | R4 median | R3 p95 | R4 p95 |
|---|---:|---:|---:|---:|---:|
| Automatic external | 380 | 36.05 | 4.21 | 39.74 | 5.05 |
| F6 external | 37 | 12.02 | 1.55 | 13.48 | 1.85 |
| F2 chase | 34 | 9.50 | 1.49 | 10.63 | 1.92 |
| Other views | 81 | 9.91 | 1.37 | 25.10 | 4.07 |

Each entry is elapsed milliseconds per scene. Lower is better. The measurements include foreground rendering, terrain and the structure pass with distant buildings enabled. They exclude game execution, loading, audio, presentation and the display. They describe the rendering portion of one machine's workload.

The Windows test PC used an eight-core Intel Core i9-9900K with 16 logical processors. R3 used a single rendering thread. R4 allowed up to six including the caller. Each of 532 input records ran four times per build in memory. The test warmed both libraries and alternated which ran first between scenes and repetitions. The median and nearest-rank 95th percentile pool all timed observations within each group. Replaying a capture measures a fixed scene. Consecutive views from one flight are correlated.

A separate unthrottled run replayed the same 4,242 refreshes through each packaged Windows frontend with dummy video and audio. Across its 380 external scenes, the internal render timer measured a median of 36.38 ms in R3 and 4.10 ms in R4. This is a single integration check. Real-time pacing was disabled.

## Correctness checks

All 532 pairs agreed on the full pixel buffer before the structure pass, return value, 24 status words and cumulative texture counters. The 380 automatic and 71 manual external views also matched the packaged Windows output after the building pass, byte for byte. A separate 242-input check matched R3 at one, two, six and eight rendering threads. It included legacy captures with invalid page identifiers to test fallback output. These sets overlap.

The [paired shot records](rendering-r4.csv) compare a new R4 run against archived R3 and standard Flight Deck 1.6.2 runs. The fixed-cycle DOSBox core ran the same 32 training and 17 opening campaign cases per difficulty. The original simulation grid stayed at 15. No clock replay or cycle compensation was applied. The three runs agreed on all 147 launch ticks, shot outcomes, sampled flight tracks and damage histories. All 84 credited kills were on the same cases. The archived floppy tests answer a different question about game balance.

The host consumed 190,039 completed views, 8,410 via the automatic external path. All per-shot scene and terrain counters matched R3. Both observed 61 drawing starts superseded before completion. No completed view was skipped or rejected. Separate frontend runs matched 2,946 scene records after excluding renderer time. These were scripted tests. Full campaigns, display pacing, physical controller latency and Steam Deck performance remain unmeasured.

This experiment leaves the public launcher unchanged. The comparison files contain measurements only.

