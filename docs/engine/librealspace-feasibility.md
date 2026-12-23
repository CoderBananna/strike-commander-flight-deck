# Flight Deck and libRealSpace

**Feasibility study | 23 December 2026 | Windows first**

**Verdict.** A companion for Rémi Léonard’s NeoSC is feasible. Start with discovery, version reporting and a choice of launch targets. Keep the Flight Deck campaign as the default. Give NeoSC a permanent, equally usable entry with its own launch, controls, update and support options. Installation and Steam integration would be separate, explicit actions.

This study inspected public release metadata, the ZIP directory, the tagged source and the directory of an owned CD image. No NeoSC executable was installed or run. No Steam entry was created for it.

## What the evidence supports

| Capability | Confidence | Finding |
| --- | --- | --- |
| Find the original game | High | Reuse Flight Deck’s Steam libraries, GOG product registry key, uninstall fallback and Browse. Check the local files before offering them. |
| Pair the CD assets | High for the tested raw CD layout | The Steam and GOG disc images matched. Their raw CD directory contains BIGTRE.TRE, LILTRE.TRE and VOCLIST.TRE. The tagged CD loader requests exactly those archives. A boot test is still needed. |
| Check for an update | High for managed installs | The GitHub release API identifies the published release and its downloadable asset. A manually installed build may have no reliable version stamp. |
| Offer a direct Steam shortcut | High on Windows | Reuse the existing backed-up shortcut workflow. A separate stable shortcut ID keeps NeoSC controls and artwork independent. |
| Port the controller mappings | Moderate | Native input and Flight Deck’s DOSBox controls take different paths. Each binding needs verification in menus, the cockpit and external views. |
| Hand off a campaign or pilot | Unproven | No shared save, Studio mission or Southwind ledger contract has been established. Keep them separate. |
| Deck and Linux | Needs a trial | The inspected release offers a Windows x64 ZIP. Proton compatibility, focus, audio, file case and Steam Input need separate checks. |

## What is available today

The [latest-release endpoint](https://api.github.com/repos/remileonard/libRealSpace/releases/latest) returned [december_081_fixes](https://github.com/remileonard/libRealSpace/releases/tag/december_081_fixes), published 14 December 2026. Its Windows asset is **NeoSC-0.8.1-win64.zip**, 25,507,231 bytes. The release tag is a label. Parsing it as a version number would be unreliable. The ZIP directory includes neosc.exe, neosc_enhanced.exe, neosc_r4.exe, neoto.exe, configuration tools, debuggers and other games. Never choose the first executable in an archive.

The [standard](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/executables/sc/main.cpp), [enhanced](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/executables/strike_commander_enhanced/main.cpp) and [R4](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/executables/neosc_r4/main.cpp) entry points use a relative SC.DAT path in the CD build. The [asset reader](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/realspace/AssetManager.cpp) reads 2,352-byte raw sectors, including their 16-byte headers. The inspected disc has a CD001 volume descriptor at the expected offset. Use the original, unmodified SC.dat for this candidate. Flight Deck’s converted 2,048-byte-sector images and CUSTOM.ISO are separate formats. Other disc layouts need their own compatibility checks.

The working directory matters. The source requests ./assets/config.ini while the published ZIP directory lists config.ini at its root. A real launch must establish where that release reads and writes preferences. Do not move or overwrite existing player configuration on the strength of that observation alone.

## A first-class launch experience

- **Flight Deck** stays selected at startup. Launch game continues to use the original engine, the player’s existing saves and the current controller profile.
- **NeoSC by Rémi Léonard** gets a home-screen entry. Show the detected version, readiness of the owned CD, selected executable and controller choice. Offer Locate existing copy, Check for updates, Play, Project page and Release notes. Give it the same D-pad focus, A/B conventions and full-screen return behaviour.
- **Steam** gets independent entries for the engines if the player wants them. Use a stable launcher target, a fixed shortcut name and the correct working directory for each. Update the selected version behind the stable target. Preserve artwork and personal mappings across upgrades. Make removal reversible.
- **GOG owners** can play without a Steam purchase. The purpose of a [non-Steam shortcut](https://help.steampowered.com/en/faqs/view/4B8B-9697-2338-40EC) is to start the program through Steam and use a per-game controller layout. Steam and Galaxy should never be prerequisites for native NeoSC controls.

## Input choices

1. **NeoSC native** should be the initial choice for NeoSC. The [event manager](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/engine/EventManager.cpp) distinguishes gamepads and joysticks. The [action system](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/engine/InputActionSystem.cpp) uses device-specific bindings. Preserve the player’s own configuration.
2. **Flight Deck layout for NeoSC** could carry over the physical arrangement for throttle, target, weapons, countermeasures, views and pause. Translate those actions against each release’s actual key and axis bindings. Do not install Flight Deck’s DOSBox joystick driver or copy its calibration into NeoSC.
3. **Custom** leaves a user layout untouched. Avoid assigning one physical axis simultaneously to a native analogue input and a Steam keyboard emulation. Test for doubled commands, centre drift, overlay interactions and loss of camera control. Neither input method has been shown superior across devices.

## Surviving upstream changes

Use a small compatibility table for release asset names, supported targets, data requirements and configuration locations. Check [GitHub release metadata](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) only on request. Track release ID, tag, asset ID, digest, platform and local executable fingerprint. Distinguish an unknown build from an outdated one. A personal or development build should be offered comparison and release notes, never silently replaced.

For a recognised release, offer a versioned, user-writable install directory and a private copy of the owned raw image. Verify the archive against its published digest, validate paths and layout, then test in a staging directory. Never bundle game assets. Retain the last working version and preserve user files. For an unknown package layout, retain Play for the working version and show the upstream download page. Report what changed instead of guessing an executable or overwriting settings.

## First proof of concept, if authorised later

1. Detect an existing installation without writing anything. Confirm the active target, data source and working directory.
2. Test a clean Windows launch with separate Steam and GOG source folders. Confirm video, audio, an actual flight, return to menu, save location and configuration persistence.
3. Compare native input and adapted Steam Input on the same controller. Verify one action per press and full analogue travel.
4. Exercise upgrade, interrupted download, rollback and uninstall. Verify that both engines' saves, controls and game files survive unchanged.
5. Repeat on a physical Deck through Proton. Consult [Rémi’s project](https://github.com/remileonard/libRealSpace) about a version or capability manifest before depending on undocumented settings long term.
