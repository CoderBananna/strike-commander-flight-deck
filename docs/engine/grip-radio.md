# Radio calls through the grips

If you've got the 2026 Steam Controller, try the radio in a flight. Turn the controller on, open **Launch game → Controller feedback & HUD**, tick **Radio calls through the grips** and leave **Speech** on under **Alt+O → Audio**. Give your wingman an order with **C**. You should hear the reply as usual and feel the same voice in both grips. Music stays on your speakers or headphones.

The Windows preview starts with this switched off. If the box is missing, check the controller is awake and open Launch game again. A USB receiver can be present when the controller is asleep. With several controllers attached the launcher leaves the option hidden if it can't tell which one you're flying with. The original Steam Controller and the Deck's built-in grips use different hardware.

## Catching the right moment

In Silent Relay II the game loads the radar warning before you've even got a shot off. Watching the radar go down would still fire the grips if the call were missing or the player had switched Speech off.

The English CD flight program gave us a better signal. In the Studio test flight, we saw a far pointer at linear 0x7D1DC. It changed several times in the same flight. Some of those changes were weapons. The useful fields in this build are relative to the pointer.

| Offset | What we observed |
| --- | --- |
| −3 | 03 for a spoken call and 01 for several other effects |
| +0 | 16-bit offset 0004 |
| +2 | Segment of the current VOC in conventional memory |
| +4 | Word 0102 in the samples we tested |
| +6 | Length of the complete VOC in bytes |

We check the player's aircraft, look for the descriptor in the simulator data segment and resolve the real-mode address as segment × 16 + offset. The location above is an observation from one run. The implementation locates the descriptor again when necessary. Old Creative Voice headers can stay in memory after a sound has finished.

We compare the **entire** VOC against the active profile's SPEECH.PAK in LILTRE.TRE. The nested speaker and message directories have 24-bit offsets. The top byte contains storage tags. The [terrain reader](../../scenery/maps.inc) already handles the LSB-first LZW stream used here. The Studio flight gets its own DRILL12 bank with the pilot's recordings, even when the scenery observer has a separate directory.

One active voice produces one event. If focus is lost or the simulation clock stops, we cut the grips and let the normal audio driver look after the speakers. We allow nine host refreshes for a stalled clock to distinguish a pause from normal gaps between updates. There is no queued replay when you come back. Turning Speech off in the game's Audio menu changed byte 47 of OPTIONS.CFG from 1 to 0 in the test copy. The game then stopped submitting the calls. Flight Deck leaves this file alone.

## Controller output

The hardware work in [Pixel1011's TritonLib](https://github.com/Pixel1011/TritonLib) and [SteamHapticsPlayer](https://github.com/Pixel1011/SteamHapticsPlayer) made the original Radio Check test possible. Thanks also to the SteamHapticsSinger contributors credited there. Flight Deck has its own small sender in [grip.h](../../scenery/grip.h). It uses SDL's HID interface. The external player and recordings stay out of the package.

* Check Valve 28DE devices 1302 (USB), 1304 (puck) and 1305 (internal receiver), usage page FF00. Require a live controller-state report, not just a battery or receiver notification. Bind the choice to the detected interface. Check again at launch and on the worker. Drop the route if two controllers answer.
* Decode only verified type 1 mono PCM. The 135 Hz high-pass and 3450 Hz low-pass precede resampling to 8 kHz. For a peak-normalised sample v, Voice boost uses 0.65 × tanh(2.2 × v) / tanh(2.2), with 40 samples of fade-in and 70 of fade-out.
* Report 86 hex temporarily enables PCM on sides 2 and 5. Report 88 carries two 31-byte channels. Send 15 signed little-endian 16-bit samples per channel over USB or 31 µ-law samples over the puck. Both grips get the same signal.
* The flight thread only publishes a clip number and a generation counter. It never waits for a USB write. The worker reads the bank, processes the voice, checks the link and sends the packets. On stop, cancellation or a failed write it requests PCM mode off. Reconnect before the next flight to rearm. Steam Input and the SDL rumble calls keep their own paths.

## Repeating our checks

Run Air.exe with `--verify --radio-check` in a disposable test profile with FDVIEW.conf and smoke.txt. Add `--sortie` if the game runs from DRILL12. This reports events without opening a haptic device or playing audio. For the packet checks compile [tests/grip-radio.cpp](../../tests/grip-radio.cpp) in place of Air.cpp with the same [compiler options](../../scenery/BUILD.txt). Passing a local LILTRE.TRE as the first argument also checks the speech bank. A second optional argument is the Radio Check mono reference WAV for Billy's missile warning.

In the silent replays, Strike Base used speaker 10 slot 25 for the stock call and slot 28 for the new warning. Each fired once. The same radar strike with an empty slot gave no Strike Base event. With Speech off there were no voice events. A pause interrupted a call without replaying it. The C menu produced replies from speakers 9, 2 and 1 in 1A, Tactical A1 and 12B respectively. Paired 1A and A1 stick and countermeasure runs matched across 271 and 305 rendered views, excluding host render time.

Andrew tested the standalone Voice boost sample on a Windows wireless puck. The packet tests use a fake transport to check both encodings and disconnects. Andrew also confirmed that radio calls came through in flight on the wireless controller. We haven't tested wired hardware or SteamOS playback.
