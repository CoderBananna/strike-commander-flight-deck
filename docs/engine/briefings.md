# Briefings and debriefings on the Strike Commander CD

For the next step, see [how the game chooses the next mission](campaign-progression.md).

**The campaign controls the briefing and the reaction to a flight.** Jumping straight into `STRIKE.EXE` bypasses those scenes. The simulator still executes the flight objective and writes its report. A standalone viewer can follow the links below to preview the original material. Reproducing the campaign experience also requires its flags, choices, crew and scene state.

I checked the local Steam CD image, decoded both campaigns’ scripts, rebuilt the world map and read a previous isolated 1A order and result. These are static findings. I did not play through every branch. Numbers below are decimal unless prefixed with `0x`. File offsets use 2,048-byte logical sectors.

## From the briefing to the result

| Resource | Strike Commander | Tactical Operations |
|---|---|---|
| Campaign executable | `OPTTEST.EXE` | `TOPTTST1.EXE` |
| Archive and logical offset | `BIGTRE.TRE` at 5,488,640 | `TOBIGTRE.TRE` at 47,003,648 |
| Under `GAMEFLOW\` | `GAMEFLOW.IFF`, `CONV.PAK`, `CONVDATA.IFF` | `GAMEFLO2.IFF`, `CONV2.PAK`, `CONVDAT2.IFF` |
| Speech archive | `VOCLIST.TRE` at 91,097,088 | `TOVOCLST.TRE` at 62,263,296 |
| Campaign states / selectable flights | 49 / 46 | 28 / 30 |

The gameflow files contain **sibling** IFF forms `GAME`, `WRLD`, `LOAD`, `MLST`, `WNGS`, `STAT`. Keep reading after the first form. Chunk lengths are big-endian with even padding. `GAME/MISS` is a campaign state. Its own `EFCT` runs on entry. `SCEN/SPRT/EFCT` runs on interaction, subject to `REQU` visibility rules. Effects are byte pairs of command and argument. A mission selection points into `MLST/DATA`, a table of fixed **eight-byte** names. The two tables contain 47 and 37 names respectively, including unused slots. [Gameflow format and effects](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/GAMEFLOW_SYSTEM.md#L28-L46)

### 1A, Mauritania

1. `MISS 0 / SCEN 11 / SPRT 18` plays a shot, world route 0, another shot, then opens scene 20. `SCEN 20 / SPRT 12` contains `(12,0) (0,11) (22,1)`. These select `MLST[0] = MISN-1a`, play conversation 11, then open armament with loadout 1. The briefing has 12 voice cues, Stern’s `2st139` through `2st149` plus the player’s `2ai621`.
2. `OP2MISN.IFF` passes the order to the simulator. The inspected `FORM INVN` contains `INFO`, inventory, player equipment, pilot identity and team. In `MISN-1A.IFF`, the C-130’s update program 7 sets flag 12 for success. Its destruction hook sets flag 13. Strike Base program 9 sends radio message `0x14` for success or `0x15` for failure.
3. The global scene’s exit program 1 copies flag 12 to `STAT[0]`, stores 2,500 times that flag in `STAT[1]`, and copies flag 13 to `STAT[7]`. `MISN2OP.IFF` carries eight little-endian 16-bit words in `STAT`. The CD campaign reads the first six. Check `INFO` and `EXIT` and require a fresh report. Quitting or dying can change the return path. [Result processing](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/GAMEFLOW_SYSTEM.md#L411-L440)
4. `MISS 1` tests success for flight 0, sets or clears campaign flag 72 and handles kill marks and lost planes. **The spoken debrief is conditional and interactive.** Scene 29, sprite 21, gated by flag 107, contains `(32,0) (0,15) (30,0) (0,16) (31,0) (6,107)`. This selects conversation 15 on success or 16 on failure, then marks the interaction used. The next briefing is conversation 17.

### Tactical Operations A1

`MISS 0 / SCEN 20 / SPRT 129` selects flight 0, plays `CONV2.PAK[5]` with 21 voiced lines and uses alternate armament command 43. Four Mirage destruction hooks increment flag 4. Program 3 sets flag 1 when the count reaches four. The **second** physical `SCNE` is global here. Program 2 writes flag 1 to `STAT[0]`. On return `MISS 1` sets or clears campaign flag 21, then handles flight consequences. This path has no equivalent direct pair of success/failure conversations. [Expansion commands](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/topt/README.md#L113-L146)

## Maps, images and voices

* **Travel map.** Command 18 selects `WRLD/MAPS` by `INFO`. Each `DATA` starts with a byte count followed by little-endian 16-bit x and y and a NUL-terminated city name per stop. `SPED` is optional. Base route 0 goes from Istanbul (680,148) through Cairo (676,185) to Nouakchott (543,215). The nine base and six expansion routes describe campaign travel. Flight navigation uses `AREA`, `SPOT`, player orders and `MSGS` in the mission itself.
* **Reproducing the travel map.** I verified the CD imagery against [Rémi’s annotated map routine](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/optest/annotated_segments/ovr189_annotated.asm#L788-L855). Use `OPTPALS.PAK[23]` and frame 0 of `OPTSHPS.PAK` slots at the following positions on an 817 × 437 canvas. The native 320 × 200 camera stays clear of the two uncovered corners.

  `134@(0,0)  128@(177,37)  129@(177,237)  130@(497,37)  131@(497,237)  132@(0,200)  133@(183,0)`
* **Conversation staging.** Both PAKs use 256 indexed slots and the same LZW scheme as the cinematic assets. 241 base and 118 expansion entries are populated. Commands 0 and 3 select group shots and close-ups. Each CD line stores a NUL-terminated voice identifier before the subtitle. `BCKS/BACK` in the conversation data resolves background names. For 4A, conversation 59 uses `S_BRIEF`, with option shape/palette 116/21 at y −24 then conversation shape/palette 88/53 at y 0. For 1A the initial close-up uses `AI1_S_CU` with 31/31 instead. Interactive choices and wing selection require additional state. [Conversation format and playback](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/CONV_SYSTEM.md#L43-L103)
* **Speech.** Resolve `F:<id>.VOC` case-insensitively in the matching campaign’s speech archive. Both contain `1AI086` with different content. The 2,301 base and 1,133 expansion entries all use Creative VOC block type 1, codec 0, time constant 166. Of 2,338 and 1,332 named cues, one per archive did not resolve directly, base conversation 99 `2AI437` and expansion 111 `1FA038`. Use subtitle fallback. The [CD player normally chooses speech or subtitles](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/CONV_SYSTEM.md#L836-L849).

**Avoid assuming one briefing and two debriefs per flight.** Base 5A plays conversations 75 and 74 before immediate departure. 14B follows midgames 14 and 15 without a standard conversation. Base variants 6B/6X share 101 and Tactical C3/CY share 36. A custom mission can use its own briefing and outcome text alongside the native result. Reusing stock dialogue without checking its conditions can describe the wrong flight.

## The Silent Relay II implementation

**Try it in Asset Studio → Mission designer → Silent Relay II → Brief & fly.** Choose Play voice for the pre-flight message. Click an order to select its marker on the chart. Choose Briefing room to write or record a different message for each outcome. On the portable companion choose View briefing to preview the same chart.

The [designer](../../studio/designer.js) keeps the game's split between campaign presentation and flying. The new pre-flight and post-flight scenes run in the local browser. The [map](../../studio/brief-view.js) samples the selected region from the player's own game and plots the actual mission plan, including reserves and their activation conditions. No campaign scenes or voice banks are redistributed. This version does not inject new conversations into the campaign.

### Project and flight boundaries

* Project version 4 adds a `presentation` object to versions 1–3. The permitted keys are `briefing`, `success` and `failure`. Each contains `text` and an optional `pcm` recording. The limit is 2,400 Unicode code points per message and 0.2–60 seconds of unsigned mono 8-bit samples at 11,111 Hz, encoded in base64. Missing scripts use a generated description. The example uses synthetic voices, including a briefing captured through the editor's microphone path from a simulated device.
* [The compiler](../../studio/compiler.js) removes the presentation from a copy of the project before submitting the flight request. It chooses the existing version for the resulting mission. The [native radio system](mission-scripting.md) still handles the short warning during the flight. Authors should share the JSON if they want others to hear the voices.
* The [Windows bridge](../../windows/Studio.cs) assigns each custom test flight a random ID and keeps the last 16 statuses in memory. The editor retains the corresponding design and the latest completed report in that tab. Only the launcher's existing confirmation can start a test. Cancelling it leaves the last debrief available.
* [The report reader](../../windows/StudioFlight.cs) checks the private `DRILL12/MISN2OP.IFF` after the process returns. CD tests with the Studio marker and one lost jet returned `EXIT=2` on ejection and `EXIT=3` on pilot death after choosing Continue. Abort returned 4. See [the report tests](campaign-progression.md). For `EXIT=1`, `STAT[6]=122` identifies the custom script, `STAT[7]=1` indicates a protected loss and takes precedence, and `STAT[0]=1` indicates mission success. The indices are zero-based 16-bit words. This marker belongs to Studio, not to the stock campaign. Missing, malformed and inconclusive results get a neutral report. A failed game process also gets a neutral report.
* The map is a snapshot of planned positions at launch. This pipeline does not collect individual kill locations or a flight track. Keep the tab open until the game returns. The Windows launcher also shows a concise outcome if the tab has closed.

### Checks on this build

The narrated sample produced the same 1,434-byte mission, 254-byte inventory and launcher request as the version 3 radio example. In a test with standard game inputs the destroyed radar appeared at emulator sample 2,280 and two MiG-29s at 2,300. These observations are sampled every 20 steps. Two separate diagnostic copies used an extra checkpoint to exercise both final outcomes. One triggered destruction of both reinforcements and one triggered loss of the C-130. The diagnostic hooks are absent from the distributed project. The CD interpreter produced the following eight little-endian words.

| Probe | STAT | Browser selection |
| --- | --- | --- |
| Required objectives complete | `1 0 0 0 0 0 122 0` | Success |
| Transport lost | `0 0 0 0 0 0 122 1` | Failure |
| Flight ended before a report | No file | Incomplete, no outcome voice |

The browser tests passed the resulting reports through the Windows result reader and the Studio server using a test harness. They also checked cancellation, editing during a flight, switching Studio tabs, replay, recording, and JSON export and import. The branch diagnostics do not establish mission balance or constitute a full player-flown victory. Physical microphone and Steam Deck testing remain open.
