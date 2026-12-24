# Weapon, flare and chaff feedback in Flight Deck 2.1.2 Test 3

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

Windows stores three independent choices in the preview profile. The values 1, 2 and 4 select HUD count, countermeasure rumble and weapon rumble respectively. On SteamOS, Flight Deck.sh creates FDHINT.DAT with the three ASCII bytes FCM and one flags byte. Bits 0 and 1 select the count and vibration. Bit 3 selects weapon rumble. Bit 2 asks the 64-bit host to keep original graphics for that flight. The mission route in FD12.SEL stays one byte. With all three switches off, normal flights keep their existing launch path.

## Following a shot

The rocket pods gave us a clue. Fire once with two pods fitted and you still have two pods. The rocket count goes from 38 to 36. The last salvo also removes the empty pods. If we just watched the hardpoints, we'd miss nearly everything.

The offsets below are decimal unless prefixed with 0x. Read the stores pointer as above, then follow the projectile and ammunition changes together.

| Location | What we saw in the simulator |
| --- | --- |
| Stores +17 | Near pointer to the most recent projectile. Read its class word at +0 and use the far pointer at +14 to find the model name at model +43. |
| Projectile +0x57 | Near pointer to the firing aircraft for missiles, rockets and bombs. Cannon tracers need a separate check. |
| Stores +30 | Word counting rockets, including those left in partly used pods. |
| Stores +52 and +56 | Far pointer to stations and a word counting them. Nine on the F-16, five on the F-22. |
| Station +0, +19, +26 | Station index byte, ammunition word and eight bytes of model name. Each entry spans 35 bytes. Station zero holds the gun. |

| Class | Names in memory | What earns a pulse |
| --- | --- | --- |
| 0x3032 | 20MM | A decrease at station zero only, up to five rounds. Each observed burst used five. |
| 0x2842 | SWINDERJ, SWINDERM, AMRAAM, AGM-65D | A matching missile leaves a station. |
| 0x2842 | M261 | Rocket count falls. Ignore pods disappearing in the same step. |
| 0x27B6 | MK82, MK20, GBU-15G | Matching bombs leave the rack. A pair gets one heavier pulse. |
| 0x269E | DURANDAL | Same check, different class. The runway test got no release. In flight the same weapon dropped in pairs. |

[The observer and pulse table](../../scenery/countermeasures.h) run on the host. Invalid pointers, a changed rack or loss of focus reset the sample. A refill sets the new baseline. The observer can see only the most recent projectile in a step. If a defensive pulse and a weapon pulse coincide, the defensive pulse takes priority. This confirms release only. It tells us nothing about a hit.

## Checks

- Mission 1A, 64 alternating button presses. Exactly 60 releases, ending on F 0 and C 0. The four extra presses produced no events.
- With feedback on and off, all 272 sampled scenes in the paired enhanced 1A run matched on every logged field except host rendering time.
- Tested mission 15A with the harder Prideaux disc and original picture. Tested A1 in Tactical Operations with joystick input, extended scenery and distant buildings.
- The Windows integration tests cover all three switches. The portable tests cover the DOS menu, joystick input and launch arguments. The SDL virtual controller test exercises the two pulse strengths, stopping and disconnection. Physical vibration on a Deck or gamepad still needs a flight test.
- Seven scripted CD flights covered all nine loadout choices plus the cannon. Two flights used custom loadouts in isolated copies. The F-22 and Tactical Operations checks included missile launches. We saw 33 weapon events across the six enabled runs and none in the disabled run.
- Mission 1B with weapon rumble on and off produced the same 263 sampled scenes apart from host render time. The checks compare the recorded scene fields, not every byte of game memory.
- The SDL test checks automatic stop after a cannon burst, missile and paired bomb release. We still need hands-on feedback about how those pulses feel on different controllers.
