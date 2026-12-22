# Flight Deck changelog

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
