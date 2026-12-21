# Building Flight Deck

For normal play, use the [release ZIPs](https://github.com/CoderBananna/strike-commander-flight-deck/releases/latest). The source checkout contains no game installation.

## Create both downloads

Use Windows with 64-bit .NET Framework 4.8, PowerShell and Python 3.8 or later. Run these commands from the repository root.

```powershell
.\Build.ps1
py -3 -I tests/check_results.py
py -3 -I tools/package.py
```

Build.ps1 compiles a single WPF launcher into Build. It embeds the Steam layouts, the manual, results, logo, patch data and mission presets. The packaging script writes two ZIPs under dist using explicit file lists and prints the SHA-256 digest of each archive. It checks the extracted bytes against the build inputs.

The standard patch is distributed as a prebuilt delta in SC-Deck/changes.bin. The portable Python and Windows C# implementations adjust relocations, apply XOR records and verify the resulting executable. SC-Deck/moves.bin contains the optional selector changes. The local game data track supplies both disc variants during setup. Installation fingerprints are in [Checks.txt](SC-Deck/Checks.txt).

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
