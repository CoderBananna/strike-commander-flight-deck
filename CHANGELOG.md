# Flight Deck changelog

## 1.7.3 · Steam Deck quick install and Windows updates

- In Desktop Mode, use the [Konsole command](https://coderbananna.github.io/strike-commander-flight-deck/manual.html#deck) to install or upgrade the Steam Deck kit and run Setup.sh. The installer checks GitHub’s SHA-256 digest and makes a backup on upgrades. Manual ZIP installation remains available.
- Fixed Windows update checks that could fail during the secure connection to GitHub. The launcher now targets .NET Framework 4.8 and lets Windows negotiate TLS. Checking remains manual.
- The update screen links to the project website. GitHub releases remain available directly. The refreshed trailer ends with the project website.
- If an older launcher can’t check for updates, [download the new ZIP directly](https://coderbananna.github.io/strike-commander-flight-deck/#download). Back up your profile, close the launcher and game, then extract the entire ZIP over the existing launcher folder.
- No changes to gameplay, controls or rendering.

## 1.7.2 · Flight Deck online

- Read the [pilot’s manual](https://coderbananna.github.io/strike-commander-flight-deck/manual.html) online or in either package. All three use the same source, including new guidance on mission practice and cockpit visibility.
- Explore all 76 mission briefings, compare scenery, see controller diagrams and browse the project’s research on the [website](https://coderbananna.github.io/strike-commander-flight-deck/).
- Updated the credits and trailer. No changes to flight behaviour, controls, save formats or rendering.

## 1.7.1 · Full screen at launch

- On Windows, enhanced campaigns and practice flights now start in borderless full screen at the desktop resolution. Steam Deck already used this mode. The 4:3 image keeps its proportions.
- Press Alt+Enter to switch to a window and back. The launcher stays windowed, and original graphics remain the default for new installations.
- If the display cannot open full screen, the enhanced host retries in a window. The simulation, rendering resolution, saves and controller profiles are unchanged.

## 1.7.0 · Optional enhanced scenery

- Windows now offers Enhanced scenery on the home screen. Steam Deck uses L1 or comma through the Flight Deck Steam launch option. Both support the normal game and Jump to Mission. Original graphics stay selected on first use.
- Draw the 3D world at 1280 × 800 and use the local map to fill terrain farther out. Ctrl+F12 compares views during enhanced play. Static distant buildings have a separate switch because a destroyed structure can remain visible.
- Added a paired screenshot viewer and a shorter pilot’s manual. The original research, tests and release notes remain available in Project history.
- The scenery experiment keeps the 1.6.2 simulation patch, pilot formats and controller layouts. It includes a separate DOSBox core and a Windows x64 frontend. The portable route is experimental and requires 64-bit Proton.

### How the scenery changed

1. **Try a bigger terrain grid.** We changed the original width of 15 to 17. The extra work changed the timing of combat. Stretching the clock or returning time to DOSBox couldn’t reliably preserve every shot. We kept this approach out of the launcher.
2. **Move the horizon outside the simulator.** We captured the camera and projected terrain on the host. The original game kept its 15-wide grid and ran its own clock.
3. **Follow the foreground.** We traced both drawing pages, captured projected triangles for nearby ground and aircraft, and followed the alternate camera return through its overlay. The host holds the last completed picture across a camera cut when the original frame stays still.
4. **Close the white strip.** A banked controller flight exposed a gap where the near scene ended early. We overlapped the two terrain ranges and protected visible cockpit pixels.
5. **Restore the landscape.** We decoded height tiles, map diagonals, palette shading and original texture assignments. A separate pass matches visible buildings to their meshes. The static preview extends some buildings past the normal range.
6. **Reduce the drawing time.** The host assigns horizontal strips to CPU workers and preserves the original drawing order within each strip. On a Core i9-9900K, median automatic external draw time fell from 36.05 to 4.21 ms in a paired replay. Overall game speed depends on the machine and the simulator.
7. **Bring it into the launchers.** The renderer now follows the active game map. We checked all 18 terrain packs and opened all 76 standalone missions. On the portable route we moved inventory preparation ahead of the DOS mount to avoid stale files when switching missions.

All 147 graphics comparison shots kept the same launch tick, sampled flight track, damage history and outcome as standard Flight Deck. Tests covered 32 training and 17 opening mission cases at each difficulty. The 84 kills were on the same shots. This comparison measures the effect of rendering on Flight Deck. The historical floppy comparison is separate.

A camera transition can still pause for about 0.64 seconds. The original game took 45 display refreshes to supply a new scene in one automatic external sequence. We left the simulation clock alone. Full campaigns, physical Steam Deck, SteamOS and Proton remain to be tested.


## 1.6.2 · Manual update checks

- Select **Check for updates** beside Flight Library on Windows. Compare the installed and latest stable versions side by side, then open GitHub if you want the release.
- Press **R1 / RB** or **U** on the portable home screen with Steam integration. **B** returns to the same mission selection. A new **Check for updates.sh** helper covers Desktop Mode and direct DOSBox shortcuts.
- A check only runs on request. No automatic downloads or installs. Offline or unavailable results are shown separately from “up to date”.
- Existing controller bindings, flight behaviour and save formats are unchanged.

## 1.6.1 · Controller navigation

- Navigate the Windows launcher with the left stick or D-pad and follow the highlighted control. Press A to select and B to go back. Calibration leaves the analogue axes free for measurement.
- Press B on its own for Escape in all nine layouts. The diagrams and portable menu distinguish the B button from the keyboard B key. Pause and the existing flight controls stay the same.
- In the portable mission picker, D-pad Up and Down now step one mission at a time. Left and Right move seven. Previously Down jumped forward a page.
- This update leaves the flight patch, saves and Steam Input templates unchanged.

## 1.6.0 · Campaign saves, cash and mission selection

- Create or copy native Strike Commander .SAV and Tactical Operations .TO1 pilots on Windows and in Steam Deck Desktop Mode.
- Set campaign cash in $1,000 steps from $0 to $999,999,000. The game stores cash in thousands. The generator rejects partial thousands.
- Choose among 45 main and 30 expansion checkpoints, or preserve the original story and roster when copying. Selecting a new checkpoint resets story state and carries over the chosen pilot details, money and stores. A successful 14A leads straight to 14B. Jump to Mission still includes all 76 flights.
- Added AIM-9M, AGM-65D and AMRAAM controls. The generator checks for duplicate DOS names in both campaigns and keeps the original file.
- Confirmed all 75 generated checkpoints load and hand off the requested mission in DOSBox. Compared both generators byte for byte, checked the in-game ledgers and verified the separate C3 and CY routes. Full campaign playthroughs and physical Steam Deck testing remain outstanding.
- No changes to the missile patch, controller bindings or AI settings.

## 1.5.0 · Jump to Mission and Save Game Generator

- Replaced the six practice shortcuts with all 46 main campaign flights and 30 Tactical Operations flights, including alternate branches. Each jump uses a separate pilot, terrain and preset loadout. Campaign saves, funds and progress stay separate.
- Added searchable mission briefings with objectives, aircraft, stores, scripted contacts and known payouts. Read 45 maps from the player’s matching Steam Playtesters’ Guide, with click-to-enlarge on Windows. Plot the base for 12B and the navigation points for all 30 expansion missions from game data.
- Added Save Game Generator for new and copied main campaign SCB1.22 saves. Choose a name, pilot details and six inventory values. The generator creates a unique eight-character DOS filename and retains the full label separately. It never replaces the source save.
- Added a portable mission selector with short briefings. In Desktop Mode use Briefings.sh for maps, Save Game Generator.sh for new saves and Controls.sh for detected controller diagrams.
- Windows View controls and Print now start on the detected device’s diagram. The device selector remains available. Moved Use matching Steam Input profile directly below Launch game.
- Verified all 76 cockpit starts, 154 portable menu routes and 918 Windows launch configurations. Loaded a generated save in the game and compared the data. These checks cover entry into missions, not full campaign playthroughs. SteamOS, physical Deck, Xbox and separate GOG builds remain unverified.
- Standard gameplay, the experimental AI and Steam Input bindings are unchanged.

## 1.4.4 · Joystick steering and controller guides

- Keep calibration values independent at startup. A shared buffer in 1.4.3 could misread the centre and pull the aircraft off course.
- Bring directional filtering, release smoothing and full pitch travel to the private Steam Deck runtime. Y switches between Steady roll and Full roll. Back up and restore both gameport calibration files.
- Include Controller to Keyboard and Controller to Joystick layouts for Xbox One, Series and 360. Hold View (Back on 360) for countermeasures and additional commands.
- Open the illustrated front and rear diagrams in Controls.html or print the four-page PDF. The portable menu includes an Xbox card.
- Since 1.3.0, Windows also adds saved calibration, profile checks and repair, OpenGL output for the Steam overlay and optional steering assist. Steam trackpads use radial menus without mouse movement. R3 returns to the forward view.
- Standard gameplay and the optional AI experiment are unchanged. SteamOS, physical Deck and Xbox input still need live testing.

## 1.3.0 · One Windows launcher and Steam integration

- Choose Digital or Analogue in **Flight Deck.exe**. Your existing Flight Deck pilot works in both modes.
- Add or update one or both Steam shortcuts from Windows. Each preset opens the same executable with a matching Steam Input layout.
- Connect the Steam Deck kit to the installed Strike Commander entry from Desktop Mode. Run **Integrate.sh** again to change modes or undo setup.
- Use local Steam artwork or request SteamGridDB artwork with your own API key. Keep existing custom artwork and controller layouts.
- Back up changed Steam files and offer a way to remove the integration with Steam closed.
- The gameplay patch, standard AI and optional manoeuvre experiment are unchanged from 1.2.

## 1.2.0 · First public release

- Start six practice missions from the cockpit using a separate practice pilot.
- Read the offline manual and changelog from either Windows launcher or the DOS menu.
- View or print control cards. Switch between digital and analogue layouts.
- Compare the same 17 campaign shots at three difficulty levels in the bundled report.
- Try an optional partial reconstruction of floppy manoeuvre selection. Standard AI remains the default. The experiment earned one kill in 17 cases.
- Run Setup.sh in Steam Deck Desktop Mode to build the local profile and install controller templates.

## 1.1 · Controller preview

- Added proportional pitch and roll, a choice of Steady centre and Full range, digital profiles and an input test.
- Shared the portable pilot across both control modes.

## 1.0 · Windows preview

- Combined missile awareness, countermeasure timing, proximity, tracking, aircraft damage and live simulation clock changes.
- Added Steam detection, manual folder selection, extras and a choice of final encounter loadouts.
