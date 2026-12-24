# Cinema and the CD game's overlay calls

The CD draws its films as it goes. A PAK contains the drawings, while the soundtrack, recordings, fades and scene changes follow the executable. A useful comparison is [Rémi Léonard's account of finding the intro in the executable](https://remileonard.github.io/librealspace/2025/03/15/strike-commander-remake-intro.html). This note covers what we tested in the English CD edition. The offsets are file offsets in hexadecimal unless marked as segment addresses. Don't apply them to floppy executables or other builds.

## Following a film from the menu

The little front end in `SCCD.EXE` sets up JEMM, runs the main menu, checks its result and selects the campaign program. In a disposable directory we let it do the setup and send it from 0x9C8 to 0xA1D for Strike Commander, or 0xA07 for Tactical Operations. That second path also selects the Tactical configuration. Both lead to the game's voiced startup path.

The two campaign binaries contain Borland overlays. The first overlay header starts with FBOV at 0x58BC0 in OPTTEST.EXE and 0x54F00 in TOPTTST1.EXE. Searching the data segment for the pack names and following the references back to the overlay routines gave us this map.

| Campaign | Data segment in file | Intro call sites | First stub segment before relocation |
| --- | --- | --- | --- |
| Strike Commander | 0x51E50 | 0xC0CA, 0xC211 | 0x4B5C |
| Tactical Operations | 0x4DFE0 | 0xC1D9, 0xC369 | 0x47CC |

Both calls are far calls to offset 0x25 of the first stub. Leave the segment word in the MZ relocation table. Each successive entry below advances the stub segment by three paragraphs. Use offset 0x20 for each other scene.

| Index | Strike Commander | Tactical Operations |
| --- | --- | --- |
| 0 | Intro (MID1) | — |
| 1 | Helper, omit | — |
| 2–4 | MID2, MID3, MID5 | TO1MID1, TO1MID2, TO1MID3 |
| 5–10 | MID12, MID14, MID15, MID16, MID17, MID20 | — |
| 11–13 | MID33, MID34, MID36 | — |

The two memorial sequences share artwork. The helper at slot 1 didn't behave as a standalone film. Only the sixteen tested entries are selectable. The programme checks executable hashes and original call bytes. Never write these changes into a player's installation. The helper runs once in a scratch directory. When the routine returns, a marker replaces the start of the now unused mid1voc string in guest memory. The host sees that marker and ends the emulation before the menu can continue. There are no save files or live campaign in this directory.

## Colour and sound

Record the XRGB8888 video callback. A palette change alone can change a whole frame. An image index or a hash of the sprite bytes would miss that fade. Keep an initial 320 by 200 picture, then changed pixel spans and a full picture every hundred changes. The viewer presents it at 4:3. The old inspector still shows reconstructed backdrops and individual assets. Those choices have no effect on the film.

The game runs at the usual fixed 26,500 cycles. AdLib uses -ma, both Rolands use -mr with a verified matching Munt pair and synchronous rendering. All retain -ds25. The original driver chooses when and what to play. Silence in a scene stays silent. Capturing runs as fast as the host can manage with no audio output device. The soundtrack and pictures share the count of stereo samples delivered by the emulator. Remove only the common quiet lead before the first audio or picture, keeping 100 ms of padding when possible. A slower synth setup can delay both. Don't replace the game's cue timing with lengths from a soundtrack listing.

## Local interchange

The private FDC8 buffer starts with four little-endian 32-bit words. These hold the magic, size of the video section in bytes, audio rate (44,100) and number of stereo frames. Each picture begins with two words, the audio sample position and a payload length in words. A span header packs a starting pixel in the low 16 bits and the number of following XRGB pixels in the high 16 bits. Stereo signed 16-bit samples follow the video section. See `scenery/Cinema.cpp` and `studio/theatre.js`. This is an internal playback buffer. Other engines can use the overlay map or compare their output with a local recording without adopting this format.

For a personal MP4, FFmpeg takes the same sample stream and frames resampled at 35 Hz. The image is scaled to 960 by 720 in the original display aspect. Music exports use the separate Studio player at 32 kHz. Only a verified ROM pair and local game data are used. No recordings, ROMs or game executables go in the package.

## Checks and limits

We captured all 16 entries on AdLib, MT-32 v1.07 and CM-32L v1.02 on Windows. Every run reached its return marker. The two Roland captures of Valley flight had identical mono audio. Swapping modules doesn't guarantee an audible difference in every film. Timing can vary between sound cards. Completion and sample timing alone don't establish exact lip sync against a physical DOS machine. The portable server is tested on Windows with the same helper. Proton and physical Deck performance need a hands-on check.
