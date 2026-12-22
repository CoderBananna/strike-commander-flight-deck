# Drawing foreground terrain and aircraft outside DOSBox

[Engine index](README.md) · [Frame path and projection](graphics.md) · [Earlier experiments](testing.md) · [147 paired observations](foreground.csv)

This Windows experiment uses the standard Flight Deck 1.6.2 CD simulator at 26,500 fixed cycles, grid width 15 and no drawing time credit. It leaves all original drawing and simulation updates running. The host reads the sorted geometry and the resulting colours, then draws a separate 1280×800 picture. This is research. The released launcher still uses its usual display path.

## Which page contains the picture?

The first skyline experiment sampled guest physical 0x188000. That address captured only one of the two drawing pages used in the later tests. Of 190,039 completed scenes, 95,056 used 0x188000 and 94,983 used 0x198000. A fixed page can pair a new camera with an old scene. Resolve the mapping for each pass. Do not infer it from odd and even frame numbers.

These are guest addresses in the measured in-flight layout. D is the observed DS base 0x6FC10. W reads a little-endian guest word. The first row of the active view was located as follows.

```text
view   = D + W(D + 0x3F1A)
row0   = W(D + W(view + 2))
linear = 16 * W(view) + row0
page   = translate_guest_read(linear)
```

In these captures the linear address was 0x100000. Use the emulator's current read mapping, including any page remapping. A direct index into host RAM at the linear address is unreliable. Check bounds and validate the page against the visible picture before interpreting it as 64,000 palette indices. Other executables and loaders need independent address checks.

## Recovering the foreground

1. At DRW entry (guest 0x2B6C4), verify the data segment, the list argument 0x5162 and the caller. Save the far return address and stack position, the active page, 72 bytes starting at DS+0x4FC0, the current palette and the indexed background. Read the count at DS+0x5164 and walk the sorted far pointers at DS+0x5166. The host array has a defensive limit of 2,048 entries.
2. Read the first word of each command as a handler selector and the following signed dword as depth. The table below gives the observed locations for three projected vertices. The first two signed words of each vertex give screen X and Y. These are already rounded by the game. The strides describe the submitted commands, which differ from the terrain generator's source records.
3. At the indirect call return (guest 0x2B6EA), verify DI against the sorted list and recheck its far pointer. Compare the page against a shadow copy inside the command's clipped bounding rectangle with a one-pixel margin. Mark changed indices with the list slot that most recently changed them. Refresh the shadow for unclassified draws. A draw that writes the same index can escape this test. This is an estimate of visible ownership.
4. At the caller's return, check SS and the expected stack advance of four bytes. Save the scene. For the normal path (guest return 0x2C457), sample the final page again at guest 0x2C48D. Clear ownership wherever final indices differ from the scene or the shadow. Preserve these pixels, the cockpit art and unclassified areas. The [earlier sky mask](graphics.md) remains separate.
5. Replay eligible triangles in sorted order at four samples along each axis per original pixel. Use same-family visible samples for texture interpolation and observed face colours for small model regions. Restrict boundary changes to classified neighbours. The output keeps the original 4:3 display proportions. It can smooth wing and runway edges. It cannot restore unseen texture detail, regenerate missing faces or undo the game's integer projection.

| Working family | Handler selector | Vertex offsets | Stride |
|---|---|---|---|
| Ground | 0x1846, 0x184A, 0x1958, 0x195C | +6, +12, +18 | 6 bytes |
| Model | 0x17C1 through 0x17DD in steps of four | +6, +28, +50 | 22 bytes |

Model commands include scenery such as hangars. These selectors alone cannot identify an aircraft or its type. The counts below cover eligible rasterized triangles across views, including repeated geometry.

## Camera switches

The automatic external camera can return through a loaded overlay. In the captured training run we saw guest return addresses 0xED2A9 and 0xEB2D9. An observer waiting only for 0x2C48D missed these pictures. The diagnostic build follows the saved far return and stack, then takes the page at that return for this path. Resolve the caller each time. The byte pattern used to classify this overlay remains provisional.

Publish the camera, command list, palette and page together after a complete pass. The host keeps four snapshots and tracks their serial numbers. Between views it displays the last complete picture. A long pause during an automatic camera switch previously caused a brief return to native video.

The tested timeout starts at three times the last interval, clamped to 18–32 emulator refreshes. At refresh 10 the host refreshes a native reference image. After the timeout it holds the completed view only while at most 64 of 64,000 native pixels have changed and the view is at most 70 refreshes old. A change away from 320×200 cancels the hold. These limits are empirical. A small menu change can escape detection. No intermediate flight positions are generated.

## Results and limits

The 147 paired runs used the same observer and renderer as the Windows trial. A headless harness consumed the completed scenes. The controls are the archived standard cases in [shots.csv](shots.csv). Join on suite, difficulty and shot. The earlier [sampling definitions](testing.md#reading-the-data) apply here.

| Difficulty | Training kills, both builds | Mission 1A kills, both builds | Recorded fields matched |
|---|---|---|---|
| Rookie | 27 / 32 | 6 / 17 | 49 / 49 |
| Veteran | 25 / 32 | 6 / 17 | 49 / 49 |
| Ace | 14 / 32 | 6 / 17 | 49 / 49 |

All launch tick differences were zero. Each sampled track, damage history and every other field in the standard records agreed, excluding elapsed host time. The 84 credited kills occurred on the same shots. This compares the renderer with standard Flight Deck. The old floppy build is a separate reference.

Of 190,100 observed DRW entries, 61 were superseded before the observer recorded a complete snapshot. The host consumed all 190,039 completed views without a queue overrun, including 8,410 on the alternate path. It rasterized 9,677,357 ground and 3,754,750 model triangles. This does not establish that every display refresh was presented.

Separate Windows SDL software-display tests covered Mauritania, Arizona, Alaska and the automatic training cut. The last test presented all 725 completed views, including 380 external views. There was a 45-refresh gap (about 0.64 seconds at 70 Hz) during the cut. Holding a consistent picture prevents the switch to native graphics during that gap. The load itself can still be visible as a pause.

Across 85 captured pairs, all 1,204,533 source pixels that changed between scene and final overlay retained their final colours. Every changed output sample lay within the allowed masks. These checks cannot prove the masks identify every object correctly. A simulated gameport comparison matched 822 input, position and camera samples. Physical controls, real-time pacing, Steam Input, Steam Deck, arbitrary maps and full campaigns still need testing.
