# Building Flight Deck

For normal play, use the [release downloads](https://github.com/CoderBananna/strike-commander-flight-deck/releases/latest). The source checkout contains no game installation.

## Test the Windows joystick driver

Run these checks before packaging a changed Steering library. Use Zig 0.13.0 and a clean checkout of libsdl-org/SDL-1.2 at `a201dd2ac2a2bc541ef2cb866efcdc12339826cd`. Set `$sdl` to the checkout directory and `$zig` to the path of zig.exe. From the repository root run

```powershell
py -3 windows/input/build_input.py $sdl $zig Build/WinMM
py -3 tests/steering.py Build/WinMM/replay.exe
py -3 tests/steering_driver.py Build/WinMM $zig
```

The first test checks the filter maths. The second compiles the generated WinMM joystick source with simulated hardware readings, clock and event delivery. It loads the startup settings in the driver, including distinct values for both centres, deadzones and end stops. A controller and game installation are unnecessary for these tests.

After both tests pass, put `SDL.dll` and `SDL-source.zip` from Build/WinMM alongside the shipped `COPYING` file from Build/WinMM/source in Build/Steering. Rebuild the launcher so the embedded fingerprint matches the new driver. For a live check, compare both main axes during straight holds, diagonal inputs and returns to centre through the Steam Joystick shortcut.

## Build Windows Setup and both ZIPs

Use Windows with 64-bit .NET Framework 4.8, PowerShell and Python 3.8 or later. Before packaging, prepare the enhanced renderer as described below. For a launcher-only build the native host is optional. Run these commands from the repository root.

```powershell
.\Build.ps1
py -3 -I tests/check_results.py
py -3 -I tools/package.py
```

Build.ps1 compiles a single WPF launcher into Build. It embeds the Steam layouts, the manual, results, logo, patch data and mission presets. The packaging script writes both ZIPs and Windows Setup under dist and prints their SHA-256 hashes. It checks the extracted files against the build inputs, then embeds the same Windows ZIP in a per-user, offline wizard. The wizard takes its F-16 and lettering from site/install.sh. The build tests installation, backup, rollback and removal in temporary folders. You can inspect the wizard screenshots under Build/Setup.

Use the default command for releases. Publish Windows Setup, both platform ZIPs and the optional `Flight-Deck-Rumble-Lab.zip` with the matching tag. For a local archive-only build, add `--zip-only`.

After changing Rumble Lab, the version or the diagnostic viewer, run `py -3 tools/fixer.py --refresh` before building. This updates the marked block in site/install.sh, including the checksum for the optional ZIP. Keep the release tag in support/menu.py and the version in tools/fixer.py in sync. Run `py -3 tests/fixer.py` and `py -3 tests/report_codec.py` with Node 18 or newer available. On Windows, run `.\Build.ps1 -TestRumble` for the virtual controller tests.

The standard patch is distributed as a prebuilt delta in SC-Deck/changes.bin. The portable Python and Windows C# implementations adjust relocations, apply XOR records and verify the resulting executable. SC-Deck/moves.bin contains the optional selector changes. The local game data track supplies both disc variants during setup. Installation fingerprints are in [Checks.txt](SC-Deck/Checks.txt).

## Portable steering and diagrams

Use the same SDL checkout and Zig compiler as above. From the repository root run

```powershell
py -3 windows/input/build_input.py $sdl $zig Build/Portable --portable
py -3 tests/steering_driver.py Build/Portable $zig --portable
New-Item -Type Directory -Force Build/PortableSteering
Copy-Item Build/Portable/SDL.dll, Build/Portable/SDL-source.zip, Build/Portable/source/COPYING -Destination Build/PortableSteering
py -3 tests/controls.py
```

Build the two steering folders before packaging. For a custom portable driver, review its SHA-256 and update the exact pin in SC-Deck/flight.py before setup. The portable build sets the Windows default limits at compile time so a direct Proton shortcut works without launcher variables. Both drivers use windows/input/steering.h.

After changing layouts run `python SC-Deck/Source/layouts.py`, then `python tools/controller_art.py Build/cards.html`. This regenerates the SVGs, offline diagrams and printable HTML. Print Build/cards.html in a Chromium browser using A4 landscape with headers and footers off and save as docs/Flight-Deck-Controls.pdf. Check all four pages. FLIGHT.BAT is the maintained batch source and includes the practice and printing routes.

## Integration checks

Run .\Build.ps1 -TestIntegration and py -3 -I tests/steam_setup.py for isolated tests of install, refresh, removal and rollback. These use synthetic Steam files and simulated artwork responses.

## Optional developer checks

The DOS helpers are already built. To regenerate them, install keystone-engine 0.9.2 in a development environment and run the scripts below. The layout generator uses only the standard library. Regenerating the menu changes the installed menu fingerprint, so check the migration logic before shipping a replacement.

```powershell
python SC-Deck/Source/menu.py
python SC-Deck/Source/route.py
python SC-Deck/Source/stick.py
python SC-Deck/Source/layouts.py
```

To check the extra manoeuvre code, install keystone-engine and capstone for the first command and unicorn for the second. Provide your own local standard Flight Deck STRIKE.EXE, your original F1.4 executable and the TURN12.EXE produced during portable setup. The checks verify the expected fingerprints. Run Python with assertions enabled.

```text
python tools/check_selector.py "path/to/profile/STRIKE.EXE"
python tests/selector.py "path/to/F1.4/STRIKE.EXE" "path/to/profile/TURN12.EXE"
```

The first script assembles the experimental selector in memory and checks the shipped delta. The second exercises the two candidate routines in an isolated x86 emulator. [Test scope and limitations](results/README.md)

## Private testing

The Windows launcher accepts `--render DIRECTORY` and `--verify DIRECTORY` for a separate local QA profile. They expect a compatible Steam installation with its Extras PDFs. Use an empty scratch directory **outside this repository**. Verification builds private game copies and may import local pilot files. Never publish the resulting directory or a configured SC-Deck/profile. On a configured portable copy run `python3 -I flight.py verify` to check both discs and the launch files.

## Mission catalogue

SC-Deck/Missions.json is shared by the Windows build, portable setup and DOS menu generator. After editing it rebuild menu.py and route.py, then the Windows executable. The pack offsets target the verified CD image. The scan records store a JPEG offset, byte count and four crop bounds in thousandths of page dimensions for the exact supported PDF. Both viewers validate the PDF before reading images. Never distribute Private briefings.html, the source PDF, pilot files or a prepared profile.

Run `python tests/operations.py` for catalogue and save checks. The portable briefing viewer uses a browser, and the portable generator uses kdialog in Desktop Mode.

The optional checkpoint object in Missions.json is shared by both save generators. Stage and after are campaign script IDs. Room picks the scene to resume in. Days, flags and wins select the branch. 14B has no normal interactive starting scene. The game starts it from 14A. Test a new route in the matching campaign and check the mission identifier written to OP2MISN.IFF after launch.

### Controller navigation checks

Run `Build.ps1 -TestIntegration` on Windows to exercise focus, calibration, confirmation and cancellation. Run `python tests/controls.py` to verify all 15 layout files. After rebuilding `SC-Deck/DECK.COM`, run `python tests/portable_menu.py` with the Unicorn Python package to drive the DOS menu with simulated keyboard and gameport input.

Run `python tests/updates.py` to test the portable update helper against simulated GitHub responses. The Windows integration tests also exercise the update panel offline. For a live check, select Check for updates on Windows or run `python -I SC-Deck/flight.py updates`.


## Enhanced scenery

Both public downloads contain a 64-bit Windows frontend, the patched DOSBox core, the CPU renderer and their corresponding source. The portable kit uses Proton. For a reproducible starting point, extract only the Scenery folder from the matching [release](https://github.com/CoderBananna/strike-commander-flight-deck/releases) into Build/Scenery. This supplies the upstream DOSBox source snapshot, runtime dependencies and licence notices. Use the current checkout’s [source and build commands](scenery/BUILD.txt) when rebuilding native components.

Rebuild the launcher after changing any runtime binary. The Windows launcher embeds a hash list, and the portable kit reads the same list from the release folder. The packaging tool compares all engine files with that list, checks the upstream archive and includes only named source and runtime files. Never package a live profile, generated map caches or diagnostic frames.

For the three portable DOS programs, run the corresponding Python scripts in SC-Deck/Source with keystone-engine 0.9.2. Retain previous menu and batch hashes for upgrades. Run tests/portable_menu.py with Unicorn, tests/scenery.py and the Windows integration tests. Recheck both menu modes, an expansion sortie and a main campaign launch when changing the host or DOS environment.

### Check full screen without opening a visible game

Use the same compiler, include paths and libraries as the Air.exe command in [the scenery build notes](scenery/BUILD.txt). Substitute tests/display.cpp for Air.cpp and name the executable display.exe. Keep assertions enabled and run it next to the matching engine libraries. The test uses SDL's dummy display and sends Alt+Enter to the event handler. It checks desktop full screen, windowed mode, return to full screen, the 4:3 logical picture and hidden replay windows on both launch paths. Physical monitor handling and Proton still require interactive testing.

## Flight Deck 2.0 and Studio

Run the Windows build after editing Studio or the handbook. Build.ps1 embeds the local browser assets and manual illustrations. The portable kit copies them from the same sources. Run tools/package.py to verify the engine manifest and build Windows Setup and both ZIPs.

The campaign and squadron checks need only Node.js. The two disc tests read a locally supplied supported SC.DAT or CD.ISO. They export no game files.

    node tests/campaign.mjs
    node tests/squadron.mjs
    node tests/studio.mjs "/path/to/SC.DAT"
    node tests/campaign-flow.mjs "/path/to/SC.DAT"

See [engine notes](docs/engine/README.md) for camera timing, script records, campaign transitions and the damage recorder.

## Original CD import

For a Windows build, put the CDRuntime folder from the Flight Deck 2.0.2 Windows
ZIP in Build/CDRuntime. The importer checks the hashes of DOSBox 0.74-2.1,
SDL 1.2.13 and SDL_net before use. The portable kit does not use these files.
The original runtime and matching DOSBox source are also supplied in the
Steam installation under DOSBOX. The SDL archives come from libsdl.org.

Run Build.ps1 -TestIntegration with FLIGHT_TEST_ISO pointing to a compatible
ISO for the optional read-only fixture tests. FLIGHT_TEST_RAW can also point
to SC.dat in a verified Steam folder. These tests create temporary profiles
and do not start any of the imported programs. A physical drive needs a
separate hardware test. The original CD check covers the 83,972 Mode 1 data
sectors only. The importer does not archive audio tracks or subchannels.

### Controller checks

Compile tests/controller_ports.cpp with MinGW C++17, -Iscenery -lwinmm -lgdi32 -ladvapi32. It simulates sparse and missing devices, button identification, centre offsets, shifted commands and release. Run both variants of tests/steering_driver.py as well. These checks cannot establish the axis order a particular USB driver will expose.

Run python tools/controller_art.py cards.html to refresh the SVGs and the offline guide. Print the generated cards.html with background graphics enabled and CSS paper size, with no browser headers. Save the 11-page set as docs/Flight-Deck-Controls.pdf and page 5 as docs/Extreme-3D-Pro-Controls.pdf.
