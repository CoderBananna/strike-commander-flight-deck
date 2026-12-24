# Flares and chaff in Flight Deck 2.1.2 Test 2

The right-hand weapons display gives us a handy way to check what the simulator actually did. Press W, note F and C, then release one flare and one bundle of chaff. In mission 1A the F-16 started on 30 of each. In 15A the F-22 carried 60 of each.

## Finding the counters

In an isolated practice flight we compared memory before and after alternating the two controls. Only one location followed each count through the entire sequence. The absolute addresses moved between missions, so the observer follows the player's pointers on each emulation step.

These are offsets for Flight Deck's verified CD executable in the bundled 64-bit DOSBox host. The two Prideaux settings select different data on disc. Neither runs the floppy executable.

| Location | Reading |
| --- | --- |
| DS base 0x6FC10 plus 0x5092 | Little-endian near pointer to the player |
| Player +0, +80 | Class word 0x25F6 and side byte 1 |
| Player +14 | Far pointer to model data. Check the name at model +43 for F-16 or F-22 |
| Player +90 | Far pointer to the stores record |
| Stores +9 | Near pointer back to the same player |
| Stores +58, +60 | Unsigned 16-bit counts of flares and chaff respectively |

For these two far pointers use 0x108000 + offset + 16 × segment. Each part is a little-endian word. Check every pointer against the RAM size before reading. These observations cover the tested CD build and its memory layout. Other executables need their own measurements.

## How the preview works

The observer reads guest RAM once after each emulation step. A decrease of one on the same aircraft triggers the matching cue. Reacquiring focus or changing aircraft establishes a new baseline. A refill, an invalid pointer and a key press with an empty dispenser give no confirmation.

The host draws the counts after presenting the original or enhanced texture to the renderer. Each count stays up for 1.45 seconds. The two timers are independent. SDL requests an 85 ms pulse for a flare and a 135 ms pulse for chaff. Steam Input, Proton and controller firmware can all change what reaches your hands. With ambiguous controller identities we skip vibration.

Windows stores the two choices under the preview profile. On SteamOS, Flight Deck.sh creates FDHINT.DAT with the three ASCII bytes FCM and one flags byte. Bits 0 and 1 select the count and vibration. Bit 2 asks the 64-bit host to keep original graphics for that flight. The mission route in FD12.SEL stays one byte. With both switches off, normal flights keep their existing launch path.

## Checks

- Mission 1A, 64 alternating button presses. Exactly 60 releases, ending on F 0 and C 0. The four extra presses produced no events.
- With feedback on and off, all 272 sampled scenes in the paired enhanced 1A run matched on every logged field except host rendering time.
- Tested mission 15A with the harder Prideaux disc and original picture. Tested A1 in Tactical Operations with joystick input, extended scenery and distant buildings.
- The Windows integration tests cover both switches. The portable tests cover the DOS menu, joystick input and launch arguments. The SDL virtual controller test exercises the two pulse strengths, stopping and disconnection. Physical vibration on a Deck or gamepad still needs a flight test.
