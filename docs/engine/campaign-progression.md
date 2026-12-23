# Campaign progression in Strike Commander

## Flying Operation Southwind

Open **Campaigns** from the Flight Deck home screen and choose **Brief & fly**. Review the map and select **Fly campaign mission**. Confirm in Flight Deck. Return to the same Studio tab after the flight. Close the debrief to inspect a returning F-16 in **Squadron**, or choose **Next briefing** if the jet is ready.

| Mission | On success | On failure |
| --- | --- | --- |
| 01 · Silent Relay II | 02 · Open Corridor | 03 · Fuel Cut |
| 02 · Open Corridor | 04 · Last Light | End in defeat |
| 03 · Fuel Cut | 04 · Last Light | End in defeat |
| 04 · Last Light | Campaign complete | End in defeat |

Silent Relay II has recorded sample narration and an in-flight radio warning. The three follow-ups have written briefings and debriefs. Select a slot and choose **Edit in designer** to add recordings or change the mission. Return to Campaigns and choose **Replace from designer** to keep its links.

**Save campaign** downloads the whole project and flight log. Use **Open campaign** to resume the downloaded JSON. Progress stays in the current browser tab until saved. **Export fresh start** makes a copy without the log. Both files include any voice recordings. Campaign flights run on Windows. The portable Desktop Mode companion supports editing and preview.

## The original branch after 11A

The campaign selects a flight separately from the next story state. That distinction explains how two different missions can share a briefing. The following values were read from the supported CD edition. Indices and instruction bytes are decimal.

1. In `BIGTRE.TRE`, the `GAMEFLOW.IFF` entry begins 5,138,741 bytes into the archive. Read the sibling `GAME` and `MLST` forms. In the latter, `DATA` uses fixed eight-byte names. Slot 32 names 11A, slot 33 names 11B and slot 46 names 11X.
2. State 36 sets its next state to 37 with `(13,37)`. Scene 20, sprite 12 selects slot 32, plays conversation 185 and opens loadout 3. The game writes the order to `OP2MISN.IFF`. The simulator returns its report in `MISN2OP.IFF`.
3. State 37 sets its successor to 38. In scene 20, sprite 12 the effect stream starts with `(32,32)`, testing the success of slot 32. Success selects 33 and sets flag 73. The else branch selects 46 and clears the same flag. Both paths continue through conversation 191 and loadout 13.

| Command pairs | Interpretation |
| --- | --- |
| `32 32 / 12 33 / 6 73` | If 11A succeeded, select 11B and set flag 73 |
| `30 0 / 12 46 / 7 73 / 31 0` | Otherwise select 11X and clear flag 73, then end the conditional |
| `0 191 / 22 13` | Shared briefing and loadout |

The 6B/6X, 8B/8X and 10B/10X selectors instead test flags 214, 211 and 213 respectively. Tactical Operations also uses visibility conditions on separate sprites, for example B1 and BW in state 2. Its scene 29, sprite 104 contains single-byte `EFCT` values of 16. The inspection script treats that as a save command with no explicit operand. The IFF padding byte is outside the declared length. How every executable revision handles that byte has not been established.

The byte sequences and counts were checked against the local game data. Command interpretation draws on [Rémi Léonard’s gameflow research](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/GAMEFLOW_SYSTEM.md). See also [the flight report and conversations](briefings.md).

## How the editor links missions

Flight Deck handles the branch in Studio. The simulator runs one original-format mission at a time in its private test profile. The game’s campaign files and pilot saves remain untouched.

### Finances, casualties and aircraft

The original campaign manager loads a preflight save, applies the simulator report and then continues the story. It uses units of $1,000. Mission scripts determine earnings. The campaign manager charges 500 units per lost jet, applies overhead on departure, and handles purchases separately. The named deaths and lost aircraft are different lists. See [Rémi Léonard’s report reader analysis](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/analysis/GAMEFLOW_SYSTEM.md#L411-L440). The CD test results below concern the simulator’s output in a custom sortie. The campaign manager’s subsequent choice of cinematic or save reload is a different step.

| Action in the CD simulator | EXIT | JETS | Southwind response |
| --- | --- | --- | --- |
| Destroy the protected transport | 1 | 0 | Follow the failure route. Keep the pilot and aircraft. |
| Eject with Ctrl+E, then click Continue | 2 | 1 | Retire the jet and keep the pilot. |
| Crash into terrain, then click Continue | 3 | 1 | Retire the jet and the pilot. |
| Crash into terrain, then click Abort | 4 | 1 | Keep the previous checkpoint, including cash. |

Both Continue cases were repeated. The player death left `DIED` empty. Treating a missing name as a rescue would have lost the distinction. Studio requires the custom script marker, a matching report and one lost jet for exits 2 and 3. Other unrecognised outcomes leave progress unchanged. Named casualties in `DIED` are kept separately. No tested Southwind sortie returned a named NPC death. The standard CD story may reload a save after a death. Sending up a reserve pilot is a Southwind rule.

The mixed 1B inventory supplies the initial nine weapon bins. Each `WPNS` record is a little-endian 16-bit count followed by an eight-byte weapon name. An exhausted Maverick bin disappeared entirely from the report. Match by name and initialise omitted bins to zero. Two counts in `KILL` precede the eight-byte name. `SCOR` accumulates across flights. The next `OP2MISN.IFF` carries the selected four-byte `CALL`, remaining stores and a capped loadout. A test with reserve pilot Hawk passed a single AIM-9J, one Mk 82 and zero Mavericks into Fuel Cut. The GOG simulator reached the cockpit with that order.

Southwind begins with three callsigns and three aircraft. Choose opening funds, recurring cost and win fee before the first flight. Defaults are $1,500,000, $100,000 and $350,000. A nonzero native payout in `STAT[1]` replaces the win fee. There is no mid-operation resupply. A new campaign JSON version 2 adds the contract and per-flight events. The reader walks the log to rebuild dispatch, funds, availability and stores. Fresh exports and restarts discard events and retain contract settings. Existing version 1 files retain their earlier behaviour.

The report omits partial damage. The [live inspection recorder](in-flight-inspection.md) samples 24 systems before the jet disappears. Light damage costs $60,000 to repair, heavy damage $180,000. The player can defer payment. Unrepaired jets stay grounded. Lost jets cannot be repaired. These are optional Southwind maintenance rules. The game starts the next available jet in normal flying condition. The editor never changes a stock save or injects partially damaged systems.

The `flight-deck-campaign` version 1 JSON contains a title, zero-based `start`, a `flights` array and a `history` of success or failure strings. Each flight holds a complete mission plus `success` and `failure` destinations. A null destination ends the route. A link to the same slot retries it. The editor checks for unreachable missions and paths without an ending. It accepts up to 24 missions and 24 MB total.

The next mission is recomputed by walking the log from the start. The current slot and log length must both match the outstanding flight. This prevents a duplicate report from advancing twice, including on a retry. A missing, cancelled or inconclusive report consumes no result. Mission changes are locked after a confirmed result so past choices stay reproducible. Restarting unlocks the routes.

## Checks

* Run `node tests/squadron.mjs` for dispatch, payments, repairs, pilot rotation, inventory, older files and invalid saves. Run `Build.ps1 -TestIntegration` for the native report reader, full-screen launcher and controller checks. Run `python tests/portable_menu.py` with Unicorn for the portable preflight and menu checks.

* Run `node tests/campaign-flow.mjs "/path/to/SC.dat"` to inspect the installed CD. The base game has 49 story states and selects 46 flights from 47 slots. The expansion has 28 states and selects 30 flights from 37 slots. This is a static check of the script data.
* Run `node tests/campaign.mjs` for routing, rejoining paths, retries, terminal states, invalid reports, duplicate results, imports, removal and resume. Run `node tests/studio.mjs "/path/to/SC.dat"` for the underlying mission compiler.
* Open Corridor, Fuel Cut and Last Light each returned a winning report under scripted controls in the CD simulator. The two opening reports came from the earlier controlled Silent Relay II diagnostics. The browser harness passed those reports through the Windows reader and followed both paths through Last Light. It also tested cancellation, an incomplete flight, save and reopen, project editing, the portable companion and small viewports.
* These checks do not establish individual player difficulty. No continuous human playthrough, physical Steam Deck run or campaign transfer to libRealSpace was performed.
