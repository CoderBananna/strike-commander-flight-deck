# Comparing the floppy and CD games

The reference was the original **F1.4 floppy edition**. Standard Flight Deck runs a locally patched Steam CD binary. The optional experiment adds only a different pilot selector to standard Flight Deck. The CD and Floppy choices in the launcher refer to the final opponent's equipment. Both run the CD game.

## Opening escort

[All 51 matched cases](../SC-Deck/Campaign%20shots.csv) · [Input cases](../tests/cases.json) · [Offline report](../SC-Deck/Campaign%20comparison.html)

We launched mission 1A in isolated DOSBox test profiles. F1.4 used 25,000 fixed cycles and the CD builds used 26,500. Each used live simulation time. The laboratory scripts reset the game and repeated a defined sequence of inputs.

- The first case used the initial merge. The other 16 used controlled approaches behind the third MiG in spawn order, labelled MiG C.
- After 1,908 frames the test harness set the player's position using the chosen offset from MiG C along the player's forward axis. It waited another 35 frames, pressed T the specified number of times, waited the final delay and fired one AIM-9J.
- The game reported each selected intelligence setting in memory. All three opening MiGs retained the value 6 in the pilot field used by the tested skill checks. Each build produced the same tracks and credits across the three settings for this encounter.
- We sampled the first assigned aircraft, target retention, awareness and missile position. Kill credit comes from the player's debrief record. A zero can mean a miss or a hit without a kill.

| Per 17 shots | Player kills | Kill credit agrees with F1.4 | First target agrees | Both agree |
| --- | ---: | ---: | ---: | ---: |
| Floppy F1.4 | 8 | Reference | Reference | Reference |
| Standard | 6 | 11 | 9 | 7 |
| AI experiment | 1 | 8 | 2 | 2 |

The target count includes cases in which neither game assigned a target. Both experimental target matches were of that kind. The experiment reproduced none of the eight floppy kills. No game build in the release contains the laboratory's repositioning code.

For the 16 tail setups, mean absolute tail-aspect error fell from 16.56° to 12.43° with the experiment. Mean range error rose from 109 to 123 game units. Better alignment alone could not reproduce the original seeker behaviour. The conditions repeat one encounter and cannot establish typical campaign odds.

### Reading the CSV

The offset is the scripted starting distance in game units. The geometry columns measure MiG C at trigger time regardless of lock. The sampled range is to the missile target, with negative values indicating no target. The held field requires an assigned target throughout the observed samples. The track digest includes local object addresses and ticks, so compare it only within a build.

### AI selection

The opening MiGs had 13 manoeuvre entries on F1.4 and eight on CD. The normal loops score eligible moves, add a signed preference and random adjustment, then keep the earlier candidate on a tie. The optional patch changes the evaluation order, approximates a missing move and adjusts low-skill scoring. It retains the CD firing routine and uses a timed follow action in place of the original speed-dependent move.

The two-choice test compares actual selection instructions with controlled geometry and random draws. It stops before manoeuvre execution. Of 1,200 cases, both routines picked move 7 in 1,032 cases and move 16 or its substitute in 168. This limited check cannot predict a full engagement.

## Earlier comparisons of the standard fixes

- [Training](Training%20flights.csv) matched 29 of 32 credits. Awareness, decoy use and credit agreed together on 21.
- [Ground weapons](Ground%20weapons.csv) matched stock CD credit in 12 of 14 cases. G2 and G14 differed.
- [Late campaign](Late%20campaign.csv) includes two different loadouts for the final opponent. The floppy loadout matched all ten zero-credit outcomes and eight tracking categories.
- [Aircraft components](Components.csv), [controlled player hits](Controlled%20player%20impacts.csv) and [broad collisions](Broad%20collisions.csv) distinguish fixed impact conditions from live flights. Positioning an aircraft in a missile’s path tests the damage path. It cannot measure enemy accuracy.

These tables are measurements from the development builds. The public test scripts check the recorded totals and the isolated two-choice routine. They do not automate DOSBox campaign flights. See [build and test notes](../BUILDING.md).
