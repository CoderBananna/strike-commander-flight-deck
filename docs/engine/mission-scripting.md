# Building a new Strike Commander mission

Open **Asset Studio → 05 Mission designer**. Choose **New blank**, pick a region and place your F-16. Add a target or a fly-through zone, then set the position and orders of the other units. **Save JSON** writes an editable project. On Windows choose **Test flight** and confirm in Flight Deck. Leave the launcher and browser open. Flight Deck reads the game's result when you return.

[Silent Relay](../../studio/Silent%20Relay.json) is a complete example. Fly south through South pass, destroy the radar 6 km from your starting position and keep the C-130 alive. The hangar is optional. The MiG-21 will go after the transport. Cycle weapons with **W**, select the AGM-65D and check the target with **T** before firing.

## What makes it a new mission?

The older workshop keeps a campaign mission's script and changes selected data. The designer builds a fresh MISN form, including the cast, actors, scenes and programs. It reuses the original terrain, static airfields, models, pilot routines, effects and a mixed F-16 loadout. The game enters practice slot 1A on a disposable copy of the disc. The 1A campaign actors, dialogue and win conditions are absent from the new form. The campaign graph and saves stay separate.

[Rémi Léonard's mission work](https://remileonard.github.io/librealspace/2025/03/16/strike-commander-remake-missions-copy.html), his [area investigation](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/IMPL_MISSION_AREAS.md) and [opcode catalogue](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/MISSION_SCRIPT_OPCODES.md) helped identify the interpreter conventions. The following describes the subset used in this preview. Flag assignments, result markers and authoring limits are Flight Deck choices.

## How the game runs the script

WRLD/FILE selects the terrain. CAST is a table of nine-byte names. Each 62-byte PART record refers to a cast entry, a model, optional wreckage and a loadout. New actors use absolute signed 24.8 coordinates at offsets 29, 33 and 37. Heading and speed are 16-bit words at 41 and 43. New buildings use the sampled terrain height. A building you place can have its own destruction handler even if a similar building already exists in the terrain.

IFF lengths are big-endian and payload words are little-endian. Odd-length chunks have a pad byte outside the declared length. Keep NAME to 14 printable characters plus its terminator. In controlled tests, adding a fifteenth character halted the CD loader with 9018-FFFF. A 40-character INFO string worked with a short NAME. The editor keeps the full title in INFO and the project.

| Event | Location | What the designer generates |
| --- | --- | --- |
| Start | PART +60 | Player navigation points and messages via A5 and AB. |
| Unit behaviour | PART +54 and +56 | Aircraft setup and attack orders. A7 refers to a cast index. |
| Enter a checkpoint | SCNE +3 | A cylindrical AREA triggers a short program setting its flag with 52. |
| Destroy an actor | PART +58 | Set its goal flag, or set the protected-loss flag and clear success. |
| Update | Global SCNE +5 | Check for loss first, then test all required flags. Wait briefly and request a normal exit. |
| Report | Global SCNE +7 | Store the outcome and a marker in the returned inventory. |

Offsets are decimal from the record payload. Opcode numbers are hexadecimal. Hook words select programs by index, with FFFF for no handler. The global scene has area FFFF and a list of actors present at mission start. Each checkpoint has its own entry hook, so a player can cross it before or after a strike.

Silent Relay uses five flag words. Word 0 means success, 1 means a protected loss and 2 prevents duplicate reporting. Word 3 is South pass and 4 is the radar. When both required flags are set, the global program sets success, waits with A0 05 and exits with 0F 01. Losing the protected transport takes precedence. The base actor runs the status-message program.

## Reinforcements in Silent Relay II

Choose **Silent Relay II** for the second example. South pass, the radar and the transport work as before. The MiG-21 still threatens the C-130. Two MiG-29s enter from the south when the radar is destroyed. You must defeat both while keeping the transport alive. Leave the MiG-21 alone at your own risk.

To create another wave, select a placed aircraft and change **Arrival** from **Mission start** to a required fly-through zone or a marked enemy target. A hollow triangle shows its arrival position and a dashed line leads back to the trigger. Several aircraft can use the same trigger. A friendly aircraft can provide support. An incoming aircraft marked **Destroy** can trigger the next group when it goes down. Optional arrivals do not extend the clock after the last required objective.

### How a reserve aircraft joins the simulation

In Tactical Operations A1, the destruction hook of Mirage PART 13 invokes object activation twice for PARTs 11 and 12. Neither is a starting scene member. This is an example from the local CD mission data. Rémi Léonard documents operation 144 in the [interpreter notes](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/MISSION_SCRIPT_OPCODES.md).

The compiler gives each reinforcement a normal CAST entry, a PART record, a spawn position, a team and behaviour scripts. Only the initial units belong to the global scene. The radar's PART +58 handler tests goal flag 4, skips the remaining work if already set, sets that flag, then performs two activations. In the generated example those instructions are **90 06** and **90 07** in hexadecimal. The two new destruction hooks set flags 5 and 6. Both flags participate in the victory check from the start, preventing the radar hit from ending the mission early. A fly-through trigger uses the same logic on SCNE +3.

A mission with arrival triggers and no audio uses version 2. The object `{"event":"destroy","index":0}` refers to the first actor in the editable roster. For `enter`, the index refers to a point. The compiler adds the two reserved actor slots only when emitting activation instructions. The editor remaps references after roster changes. Both compilers reject self-dependencies and cycles. Designs without reinforcement triggers or radio calls still use version 1.

### Verification on the CD flight interpreter

| Test | Observation |
| --- | --- |
| Matched runs with and without a Maverick strike | With fire withheld the radar remained and no MiG-29 appeared in 4,700 emulator steps. With the strike the radar wreck first appeared at sample 2,280 and both MiG-29s at sample 2,300. Sampling was every 20 steps, so this does not establish an exact delay. |
| Friendly support and enemy response | An F-15 appeared at the checkpoint. A Mirage arrived later when the radar was destroyed. |
| Chained events | A diagnostic destroyed a reinforcement and activated the next aircraft. |
| Repeat event | A later checkpoint reran the arrival logic after both aircraft had disappeared. No extra pair appeared. A separate failure marker confirmed the later checkpoint ran. |
| Outcome handling | Diagnostic destruction of one MiG-29 left the mission running. Destroying both yielded a win. Losing the C-130 yielded a failure. |
| Export and launch | Browser and Windows output matched byte for byte for 72 designs. The original Silent Relay mission remained identical and won with the original keyboard input sequence. |

The strike used normal game inputs. The tests of the final kills and loss conditions used separate instrumented scenarios. No forced kills ship in either example. A full live dogfight to victory in Silent Relay II remains unverified.

## Strike Base radio calls

Open **Silent Relay II → Radio calls → Preview** to hear the warning. To replace it, type the line, press **Record**, speak, then **Stop**. **Apply call** attaches the take. **Save JSON** keeps it in the project. A saved project includes the playable recording, so check the audio before sharing it. Use **Save WAV** to keep the processed take separately.

### From a radar hit to a voice

The game uses several message systems. The MISN message strings used for navigation are distinct from the radio lines on a pilot profile. [Rémi Léonard's interpreter notes](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/MISSION_SCRIPT_OPCODES.md) identify opcode 171 (AB hex) as the native message order. We tested it on the Strike Base actor in the CD engine.

1. The radar's destruction hook sets flag 4 and activates the two MiG-29s. Its flag is also the radio trigger.
2. Strike Base checks that flag in its update program. If the goal is complete and the line is still pending, it sets a separate sent flag and issues AB 1C for message 28. Repeated updates skip that line. Sent flags are allocated after the victory checks, so speech cannot become a required objective.
3. The STRIBASE.IFF profile inside BIGTRE.TRE contains a RADI form. SPCH selects speaker 10. MSGS contains numbered, null-terminated text entries. The launcher writes matching text to the private copy of this profile. The game controls whether text is visible. We heard the voice in the cockpit with speech enabled and did not see a simultaneous subtitle.
4. The local LILTRE.TRE contains SPEECH.PAK. Speaker 10 is itself a PAK with 33 directory entries. Speech slots 28 to 31 are empty in the verified game data. The adapter inserts uncompressed Creative Voice type 1 sounds, then updates the nested directory offsets and the outer TRE lengths. The audio is unsigned eight-bit mono at about 11.1 kHz, with a VOC time constant of 166. The 24-bit offsets and the high-byte storage tags are distinct.
5. Each test starts with a clean copy of the base archives. Only the Studio CUSTOM.ISO and its DRILL12/LILTRE.TRE receive the changes. If the updated text exceeds the 722-byte profile, the adapter shortens unused stock joke lines in that private profile to fit. Normal campaign files remain separate.

### Authoring limits and verification

Version 3 adds a radio array. Each call has an event, a zero-based index, up to 40 printable ASCII characters of text and a base64 PCM field. The two supported events are destruction of a marked enemy and entry into a fly-through zone. Use at most one call per trigger and four per mission. Each take lasts 0.2 to 5 seconds. Space events apart so game radio traffic can finish. Copying just the mission IFF does not carry the matching speech bank.

[The recorder](../../studio/radio.js) requests microphone input on Record, stops on a timer or manual stop and releases the device on cancellation. It also accepts short audio files. Both routes downmix and filter the take before preview. [The Windows adapter](../../windows/StudioRadio.cs) builds the voice bank locally. The bundled warning uses a newly generated synthetic voice.

The CD tests compared a stock transmission, a custom take and the same strike with the call removed. The custom warning followed the explosion and the two fighters arrived. The radar survived in the no-fire run. In a separate test a recorded take played at South pass, followed by the radar warning. Both a mission with a call on its final objective and the original mission returned victory. Reloading the original restored its exact speech archive. The two compilers matched across 81 designs including a four-call project. Browser tests used a simulated microphone on Windows with both local helpers. No physical Steam Deck or physical microphone was tested.

## From project to debrief

[Briefings, mission maps and recorded debriefs](briefings.md) covers the original CD campaign scripts and the version 4 presentation fields. These fields remain in Studio. The simulator receives the same flight data as before.

* [The browser compiler](../../studio/compiler.js) exports a new mission and inventory. The Windows bridge accepts a structured design. [The Windows compiler](../../windows/StudioScenario.cs) independently assembles the records and program bytes.
* [The launch adapter](../../windows/StudioFlight.cs) copies the selected difficulty image to CUSTOM.ISO under Studio flights, writes the mission into the reserved 2,540-byte extent and updates its directory length. The mixed 1B inventory is addressed to 1A in DRILL12/OP2MISN.IFF. The original regional PAK is copied into that same private directory.
* The launcher clears any old MISN2OP.IFF before a flight. A marked report has STAT word 6 equal to 122. Word 0 is success and word 7 means a protected loss. EXIT 1 with a marked win is success. EXIT 2 means the player was lost. A missing or incomplete report gives no completed result.
* Share the JSON. Keep native exports with your own copy of the game. The portable Desktop Mode helper supports editing and export. Windows runs the test flight. No physical Deck or full mission playthrough in libRealSpace was verified.

## Test record and limits

Run `node tests/studio.mjs "/path/to/SC.dat"` for the [read-only checks](../../tests/studio.mjs). The preview also went through these separate local tests using a verified CD installation.

* The browser and Windows compilers produced identical mission and inventory bytes across 55 projects. All 76 existing templates round-tripped unchanged.
* The flight interpreter returned a win for checkpoint flights in all 11 supported regions. A two-gate flight crossed them in reverse list order. A four-gate flight also succeeded.
* Eight aircraft and eight buildings loaded in grouped scenarios. A ten-unit flight completed. Separate ten-fighter and ten-building flights with four zones and a 40-character title were checked for startup.
* Scripted keyboard input flew the example and fired Mavericks at the radar. The returned STAT bytes were `0100000000000000000000007a000000`. A separate diagnostic deliberately triggered the C-130 destruction event and returned `0000000000000000000000007a000100`. The diagnostic code is absent from the example.
* The enhanced frontend accepted 149 of 149 flight views for Silent Relay and 174 of 174 on an Alaska run during two 1,120-step startup checks. These renderer checks are separate from the mission outcome tests.

The preview starts the player airborne in an F-16. It supports ten added units including reserves and four zones. All positive objectives are required. Protect is a failure condition and needs a positive objective too. The first hostile fighter in the starting group engages a protected aircraft present at the start when available. Other hostile fighters engage the player. Friendly fighters can attack the first hostile aircraft present at the start. Arbitrary branching, campaign dialogue injection and custom campaign progression are outside this preview. Clearance and format checks cannot guarantee that a mission is winnable.
