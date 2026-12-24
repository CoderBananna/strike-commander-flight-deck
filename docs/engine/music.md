# Strike Commander music in Asset Studio

Open **Asset Studio → Music** and give **Main menu** a go. Let it play for a few seconds, then switch between the sound cards. The browser prepares the same section for the new card and picks up where you left off. You can change the sound for your next flight separately under **Launch options**.

## Where the music lives

The supported CD has three groups of music. We read the directories in the player's own BIGTRE.TRE and LILTRE.TRE. The archive offsets and the music names differ from floppy documentation.

| Group | Roland bank | FM bank | CD entries |
| --- | --- | --- | ---: |
| Cinematics | RMUSIC.PAK | AMUSIC.PAK | 29 |
| Gameflow | GAMEFLOW.ROL | GAMEFLOW.ADL | 120 |
| Combat | COMBAT.ROL | COMBAT.ADL | 48 |

We followed [Pekka Leppaluoto’s track list](https://www.youtube.com/watch?v=1Rn_uXZdNOA) for names and numbering. Cinematics start at FILE0.XMI, gameflow and combat start at 1.XMI. These are labels for packed entries. You won't find loose files with those names on the CD. Where Pekka gave a group of loops one description, Studio adds numbers. We kept his uncertainties and S/F labels. The last combat entry is labelled separately because his floppy list ends at 47.

The archive reader follows nested little-endian pack offsets. Each offset uses the low 24 bits. Inside each XMI we read the big-endian IFF chunk lengths, the little-endian instrument list and the EVNT stream. One XMI tick is 1/120 second. Note durations are variable-length quantities. Each track plays through once unless you tick Repeat. The game can branch, loop or change cues during play.

## Two Roland modules

In the game the sound driver sets up the module, loads custom instruments and handles changes during a mission. The CD's Roland music setting is `-mr`. Its usual music setting is `-ma` for AdLib. The separate `-ds25` line keeps Sound Blaster digital audio. See the [Preview 5 investigation](countermeasures.md#how-the-roland-music-works).

In Studio a browser worker reads the current track, loads Munt and opens the chosen control and PCM ROMs locally. The launcher only serves a known, matched pair to the session. The CM-32L and MT-32 have independent slots. The installer keeps a working revision of each. To change revisions, back up and move that pair out of the private Roland folder before reimporting.

The MT instrument table starts with six-byte records containing a patch number, bank and offset. Each custom instrument contains 14 bytes of common data and four 58-byte partials. The player handles bank selection on controller 114, patch changes, the game's rhythm assignments, reverb and bend settings. This explains one way a standalone player can get instruments wrong even if the patches loaded. We have no record of exactly what Pekka changed in XPLAY. His mention of the Origin FX demo concerns his investigation. Flight Deck needs no demo files.

For AdLib, Studio reads the game's STRIKE.AD patches and runs Nuked OPL3 in compatibility mode. This preview uses simplified nine-voice assignment. The player doesn't run the complete game audio driver. Voice stealing, effect patches, mix levels, loop points and transitions can differ. Pekka used a physical MT-32 and mastered his recordings afterwards.

## Where the missing notes went in Preview 6

Give the first second of Main menu (`RMUSIC.PAK / FILE23.XMI`) a listen. Seven notes were missing there alone. We checked the timing first. The same 84 events on one channel spanned 13.72 seconds in Studio and 13.75 seconds in a capture from the CD game.

We then counted how many notes actually started in Munt. Studio sent all 716 note-ons. Only 434 started on each Roland. When the same key plays again, Munt sometimes needs a few samples to free the previous voice. Calling `playMsgNow` once lost the new note in that gap.

From Preview 7, Studio uses Munt's `playMsg` and `playSysex` queue. Munt retries the waiting note, and instrument changes stay in order. If that queue fills up, Studio reports it. We left the XMI timing and the in-game driver alone.

The regression test uses Munt's voice callbacks to count starts in the opening three seconds and across the whole track. Both the MT-32 and CM-32L now start all 716. That checks this particular fault. It doesn't establish that every cue sounds identical to the original hardware.

## Checks

* We decoded all 197 entries on each of AdLib, MT-32 v1.07 and CM-32L v1.02. Gameflow 97 and 98 contained no notes in either bank. The other 195 produced audio on all three devices. This is a playback check. We haven't compared every instrument against a physical module.
* We tested the two ROM pairs in isolation in the DOSBox host. With only one pair present, the matching selection produced stereo output and the mismatched selection produced none.
* For a timing check we matched an 84-note passage from FILE23.XMI against the CD game's MIDI output. The elapsed times between the first and last events were 13.72 seconds in Studio and 13.75 seconds in the game. The game measurement is quantised to emulator refreshes. We haven't established a timing match for every cue.
* We checked browsing, searching, pausing, switching devices at 12 seconds, silent entries and tab changes in a browser against both local servers. The portable tests ran on a PC. They don't cover a physical Deck.

Run `node tests/music.mjs PATH_TO_PROFILE PATH_TO_ROLAND_FOLDER` with Node 22 or later. Set `FD_ALL_MUSIC=1` for all entries. Without the second path, the test checks both indexes and plays the AdLib tests in memory. No audio files are saved.

## Source and credits

The browser synths use [Munt libmt32emu 2.8.6](https://github.com/munt/munt/tree/91d2205eb8f2591d177b257b92e2c75f830508de) and [Nuked OPL3](https://github.com/nukeykt/Nuked-OPL3/tree/267ec689abd2792469698a85bec1ebb4d57254ce). Both packages include the library sources, licences and build instructions in Studio/synth-source.zip. The build uses Zig 0.14.1 and Python 3. The XMI controller definitions in [ScummVM's Miles driver](https://github.com/scummvm/scummvm/blob/master/audio/miles.h) were useful for cross-checking the controller numbers.

Flight music by Nenad Vugrinec and Dana Glover. Cinematics by Dana Glover, Marc Schaefgen and Randy Buck. Options by Nenad Vugrinec. Additional music by Martin Galway. NIM Dynamic Audio System by Nenad Vugrinec and Martin Galway.
