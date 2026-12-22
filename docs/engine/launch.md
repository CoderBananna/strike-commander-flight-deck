# From a mission choice to a landscape

The game knows where the player is flying. The launcher only knows where the player asked to start. A campaign can move to another country, and instant action has its own terrain. Reading the current map from the running flight program makes the same renderer useful for all three paths.

## Reproduce the lookup

Use the [verified CD build and load layout](README.md#locating-the-flight-code). These are physical DOS addresses, specific to this build. See [maps.inc](../../scenery/maps.inc) for the implementation.

1. Enter flight in 1A, 6A or 8X. In the observed layout DS starts at 0x6FC10. Look for a null-terminated relative path such as `.\MAURITAN.PAK` starting at 0x7BD7E. The basename starts two bytes later.
2. Repeat in training. The basename `ARENA.PAK` starts at 0x7BD9E, 30 bytes later. A single fixed pointer would miss it.
3. Scan 384 possible starting positions from 0x7BCF0. Require dot, backslash, a complete known filename and a trailing zero. Accept repeated matches only if they all identify one landscape. Unknown, conflicting or unreadable maps leave the original picture on screen.
4. On a change, read the matching extent from the selected, verified local disc. The catalogue covers 17 mission packs plus Arena. Decode the [materials and structures](materials.md) once per map change. The terrain, material and model data for all 18 maps matched the earlier offline preparation byte for byte with like-for-like preview settings.

## Keep the game in charge

[Air.cpp](../../scenery/Air.cpp) presents video and routes controls. [stage.inc](../../scenery/stage.inc) observes DOS drawing and queues scenes. [near2.cpp](../../scenery/near2.cpp) draws them on the host. A scene occupies 483,448 bytes. No extra DOS instructions are paid for by advancing the simulation clock. The independent view can show more ground, but it cannot make distant objects interact sooner.

[Windows](../../windows/Scenery.cs) uses the selected profile. The [portable menu](../../SC-Deck/flight.py) passes a short request to the host over the existing Steam launch route. The first letter selects keyboard, assisted stick or full-roll stick. The second selects the disc. The final digit selects scenery alone or scenery with the building preview. FD12.SEL holds the normal campaign or practice index and the separate manoeuvre flag. A changed DOS environment can shift the guest load address, so the new process starts from a clean configuration. Practice inventory is staged before mounting its directory to avoid reading cached file sizes.

## What we checked

- [76 standalone mission starts](mission-starts.csv) on Windows, 46 base and 30 expansion. Each ran for 1,050 emulator refreshes with the building preview enabled. The expected maps loaded and 7,592 views passed the checks. This tests entry into flight, not completion of the missions.
- All 12 portable scenery requests reached the expected terrain in separate Windows tests using the portable boot file. An additional 72 combinations checked command construction with mock data. The Proton and SteamOS layers still need a physical Deck test.
- The [147 paired shot tests](testing.md) apply to the unchanged rendering DLL and emulator core. The launcher and map selection were tested separately. The renderer SHA-256 is `31b5b55a34b53042a570bdec2da01fd6a05cdcb1f6b6b57b16ea5ae686921277` and the core SHA-256 is `bff6d746287b471e344458f10209f826440798c776e340540a1d58c8551298a3`.
- In the training capture the last cockpit image was at refresh 3,197 and the first external image at 3,242. At about 70.087 Hz that interval is 0.64 seconds. The original view also stops changing. Drawing the same scene faster cannot produce the missing camera positions. We kept the original wait. See [rendering measurements](rendering.md).

Addresses, file extents and timing are observations for this configuration. For another edition, identify the path and validate each pack again before enabling the drawing hooks.
