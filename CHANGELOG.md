# Flight Deck changelog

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
