# Flight Deck changelog

[Before 1.0](#before-10) · [Shot 11 and the AdLib driver](#shot-11-and-the-adlib-driver)

## SteamOS and Linux web installer · Backup cleanup

Run the [Konsole command](https://coderbananna.github.io/strike-commander-flight-deck/#download) and choose **Clean up old backups**. You can remove one dated copy or all the listed copies. Setup saves older pilots and Roland files separately before removing anything. Your current game and saves stay put. Steam can stay open, and you can keep using 2.1.2.

## 2.1.2 · Controller feedback, Roland music and Asset Studio

I had to put my ear against the Deck to tell if the rumble was working. You can now try a landing pulse in Asset Studio without having to land the bloody aeroplane first. :)

### Windows

Run [Windows Setup](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2/Flight-Deck-2.1.2-Windows-Setup.exe) or extract the whole [Windows ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2/Flight-Deck-2.1.2-Windows.zip). Leave **Add Flight Deck to Steam** ticked for the controller layouts. The Windows release uses your regular Flight Deck profile. If you played a preview, keep any pilots you created there before removing it. The two profiles are separate.

### Steam Deck and Linux

Run your Steam copy once. Close the game and Asset Studio and leave Steam open. In Desktop Mode paste this into Konsole.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://coderbananna.github.io/strike-commander-flight-deck/install.sh | bash
```

Already installed, including Preview 11? Choose **Update from GitHub → Joystick** (or **Keyboard**) **→ Keep one installation**. Setup needs temporary space to verify the new copy. Once it’s happy, it removes the spare it just made. You can still choose a dated backup. Earlier backups stay put. Use the command above to get the new installer. The old preview command switches between test builds and 2.1.1.

Open **Strike Commander - Flight Deck** in Steam to fly. The regular Strike Commander shortcut runs the original game. **Strike Commander - Asset Studio** opens the browser tools. Leave forced compatibility off for both. Prefer the [SteamOS and Linux ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2/Flight-Deck-2.1.2-Steam-Deck.zip)? Extract SC-Deck, exit Steam and run Setup.sh.

### Give these a crack

- **Music and cinema.** Try the main menu theme in Asset Studio. Switch between AdLib, MT-32 and CM-32L while the track plays. Your own Roland ROMs work in the game and Studio. On Linux, open **Flight Deck - Roland setup** on the desktop and select a ZIP, a pair of ROMs or a folder. AdLib works straight away.
- **Controller feedback.** Feel the cannon, weapons, hits, afterburner, lift-off, landing gear and touchdown. You can switch effects off individually. The HUD can show the flares and chaff you have left. On Windows a supported 2026 Steam Controller can also play radio calls through the grips.
- **Steam Deck.** Rest your thumbs on the trackpads and choose **Test Deck pads** in Asset Studio. To try that in flight, highlight **Rumble strength**, press **A** until you see **Deck pads** and confirm a flight. It’s experimental. The strength still needs a hands-on check.
- **Steam artwork and controls.** Flight Deck has its own library covers, banner, logo and icon. The Deck menu has smoother navigation and the Windows launcher recognises more Steam Input layouts.
- **Optional exports.** Enable FFmpeg in Setup or Asset Studio for personal MP3 and MP4 exports. Playback and WAV work without it. Uninstall through Windows Installed apps or Manage Flight Deck.sh on Linux.

You’ll need your own game. No game files, recordings or Roland ROMs are supplied. Thanks to Pekka Leppaluoto for the soundtrack research and to everyone who tried the previews.

[Project website](https://coderbananna.github.io/strike-commander-flight-deck/) · [Pilot’s manual](https://coderbananna.github.io/strike-commander-flight-deck/manual.html) · [Report a problem](https://github.com/CoderBananna/strike-commander-flight-deck/issues)

## 2.1.2 Preview 11 · Steam artwork, Asset Studio shortcuts and Deck haptics

I had to turn the volume down and put my ear against the Deck to tell if the rumble was working. That rather defeats the purpose, so I’ve added a way to try a landing pulse without having to land the bloody aeroplane first. :)

### Steam Deck and Linux

Already on 2.1.1 or an earlier 2.1.2 preview? Finish your flight, close Flight Deck and Asset Studio, and leave Steam running. In **Desktop Mode**, paste this into **Konsole**.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.11/Flight-Deck-Preview-11.sh | bash
```

Choose **Install Preview 11**. Setup makes a dated backup and asks before restarting Steam. It asks Steam to start minimised so you can read the instructions. They’re also in Konsole.

Open **Library → Non-Steam**. Leave forced compatibility off for both shortcuts.

- **Strike Commander - Flight Deck** launches the game with the fixes. Look for **PORTABLE 2.1.2 TEST 11**. The regular Strike Commander entry still launches the original game.
- **Strike Commander - Asset Studio** opens the aircraft, maps, mission tools, cinema and music in your browser. **Flight library** has the manuals, controller cards, briefings, comparisons and project history. Save your work before closing the tab.

If you’re starting from scratch, extract the [Steam Deck ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.11/Flight-Deck-2.1.2-preview.11-Steam-Deck.zip), exit Steam and run **Setup.sh** in Desktop Mode. To go back to stable, run the command again and choose **Return to stable 2.1.1**.

### Give the trackpads a crack

1. Rest your thumbs on the built-in trackpads. In Asset Studio, press **Test Deck pads**.
2. If you feel the landing pulse, open Flight Deck. Highlight **Rumble strength** and press **A** until you see **Deck pads**. Confirm a flight to save it.
3. Try the cannon, afterburner and landing gear. The setting also covers other weapons, hits, lift-off and touchdown. Flares and chaff still use Steam Input.

**Deck pads is experimental.** It sends short pulses straight to the built-in trackpads. It doesn’t change system settings or require sudo. Use **Strong** or **Standard** with a separate controller. Ordinary rumble stays available if Linux can’t reach the pads. The software tests passed. I’d love to know how it feels on your Deck.

### Two shortcuts on the desktop

**Flight Deck - Asset Studio** opens the browser tools. **Flight Deck - Roland setup** lets you select a ZIP, select the two ROMs or search a folder. The file picker now shows ZIPs. The folder picker only shows folders.

If you’ve got the ROMs from your old MT-32 or CM-32L, give it a go. I reckon the music sounds heaps better. The helper verifies and copies the files for both the game and Studio. Choose **Music** in the blue launcher and press **A** to change sound cards. AdLib works without extra files. No ROMs are supplied.

### Windows

Run [Windows Setup](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.11/Flight-Deck-2.1.2-preview.11-Windows-Setup.exe) and leave **Add Flight Deck to Steam** ticked. Open **Strike Commander - Flight Deck Preview 11** in Steam. If you prefer the [portable ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.11/Flight-Deck-2.1.2-preview.11-Windows.zip), extract the whole folder, keep **Library** beside the launcher and use **Steam setup**. Asset Studio is still inside the Windows launcher.

### A fresh coat of paint for Steam

Both platforms have the sunset F-16, a portrait cover, a wide library card, a hero banner, a transparent Strike Commander / Flight Deck logo and a matching icon. The separate Linux Studio entry has its own teal artwork. It all works offline. You can keep your custom artwork.

[Report a problem or let me know how you go](https://github.com/CoderBananna/strike-commander-flight-deck/issues).

## 2.1.2 Preview 10 · Smoother Deck menus, stronger rumble and Roland setup

**The blue menu on the Deck no longer clears the screen every time you move the highlight.** I’ve also given the rumble a bit more of a kick. Flares and chaff were already coming through nicely, so I’ve left those two alone.

### Steam Deck and Linux

If you’ve got 2.1.1 or an earlier 2.1.2 preview, finish your flight, close Flight Deck and leave Steam running. In **Desktop Mode**, paste this into **Konsole**.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.10/Flight-Deck-Preview-10.sh | bash
```

Choose **Install Preview 10**. The installer backs up your kit and asks before restarting Steam. Launch **Strike Commander - Flight Deck** from your Steam library. Look for **PORTABLE 2.1.2 TEST 10**. The regular Strike Commander entry still runs the original game.

- **First install** — Extract the [Steam Deck ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.10/Flight-Deck-2.1.2-preview.10-Steam-Deck.zip), exit Steam and run **Setup.sh** in Desktop Mode.
- **Rumble** — Try a burst of cannon fire, light the afterburner or bring the wheels up. Select **Rumble strength** and press **A** to compare **Strong** with **Standard**. You can still switch off individual effects.
- **Graphics and feedback** — Preview 10 starts with enhanced scenery, distant buildings, the flare and chaff count and rumble switched on. It keeps your music choice. Confirm a flight to remember your changes.
- **Going back** — Run the command again and choose **Return to stable 2.1.1**.

### Got the ROMs from your old Roland?

Open **Flight Deck - Roland setup** on the desktop. Pick the folder with your MT-32 or CM-32L files or ZIP. If you can’t see the shortcut, open **Roland setup.sh** in your SC-Deck folder.

The helper checks each pair and copies it to `SC-Deck/profile/Roland` for both the game and Asset Studio. You no longer need the originals in that folder you picked. I’d keep them as a backup. If you’d like to delete them, you’ll get a list of the loose files it copied and a chance to confirm. ZIPs stay put.

Highlight **Music** in Flight Deck and press **A** to change sound cards. AdLib works straight away. You’ll need your own ROMs for the Roland options.

### Removing Flight Deck on Linux

Run **Manage Flight Deck.sh** or the Konsole command and choose **Uninstall Flight Deck**. You can keep a dated backup or delete the whole kit. **Deleting it also removes your saves, custom files and any Roland copies inside that folder.** The original Steam game and older backups stay put.

### Windows

Run [Windows Setup](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.10/Flight-Deck-2.1.2-preview.10-Windows-Setup.exe) and leave **Add Flight Deck to Steam** ticked. Open **Strike Commander - Flight Deck Preview 10** in Steam. If you prefer the [Windows ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.10/Flight-Deck-2.1.2-preview.10-Windows.zip), extract the whole folder and run **Flight Deck.exe**.

New Windows profiles start with the same graphics, HUD and rumble effects enabled. Existing Windows settings are remembered. Radio through the grips is still opt-in on a supported Steam Controller. The new rumble strength selector is on the portable launcher.

This is a test release. The menu and motor outputs have been tested in software. I’d love to hear how it feels on a real Deck. [Let me know how you go](https://github.com/CoderBananna/strike-commander-flight-deck/issues).

## 2.1.2 Preview 9 · Steam shortcuts, optional media exports and uninstall

**Windows Setup now adds Flight Deck to Steam by default.** If you just want to fly, leave the optional FFmpeg download unticked. You can add it later from Asset Studio, even if you’re running the ZIP.

### Steam Deck and Linux

Already running 2.1.1 or one of the first eight 2.1.2 previews? Finish your flight, close Flight Deck and leave Steam running. In **Desktop Mode**, paste this into **Konsole**.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.9/Flight-Deck-Preview-9.sh | bash
```

Choose **Install Preview 9**. The installer backs up your kit and restarts Steam. In your Steam library, open **Strike Commander - Flight Deck**. Look for **PORTABLE 2.1.2 TEST 9** on the blue menu. The regular Strike Commander entry still launches the original game.

- **First install** — Extract the [Steam Deck ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.9/Flight-Deck-2.1.2-preview.9-Steam-Deck.zip), exit Steam and run **Setup.sh** in Desktop Mode.
- **Return to 2.1.1** — Run the command again and choose **Return to stable 2.1.1**.
- **Uninstall** — Run the command again or open **Manage Flight Deck.sh** in your SC-Deck folder. Choose **Uninstall and keep a backup**. This removes the managed shortcut and moves your kit and saves to a dated folder. It keeps the original game and uses the same amount of disk space.

### Windows

Run [Windows Setup](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.9/Flight-Deck-2.1.2-preview.9-Windows-Setup.exe). Leave **Add Flight Deck to Steam** ticked for the shortcut and matching controller layouts. Setup asks before restarting Steam. If you’re in the middle of a game, skip that step and use **Steam setup** in Flight Deck later.

Open **Strike Commander - Flight Deck Preview 9** in Steam. The wizard refreshes your earlier preview shortcut and keeps the stable installation separate. For a new pilot it starts with Joystick. If you’ve already chosen Keyboard, it remembers.

- **Uninstall** — Close Flight Deck. In Windows **Settings → Apps → Installed apps**, find **Strike Commander - Flight Deck Preview**. The uninstaller also offers to remove its managed Steam shortcut. Your pilot saves stay put.
- **Portable** — Extract the [Windows ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.9/Flight-Deck-2.1.2-preview.9-Windows.zip) and run **Flight Deck.exe**. Use **Steam setup** to add or remove its shortcut. The ZIP doesn’t register itself in Installed apps.

### Saving music and films

Open **Asset Studio → Music** or **Cinema**. If **Save MP3** or **Save MP4** needs FFmpeg, choose **Enable media exports**. Leave Studio open while it checks the download. You can save straight away.

Both installers check for a compatible FFmpeg first. If you need a copy, the optional download is about 120 MB on 64-bit Windows or 65 MB on x86-64 Linux. Flight Deck verifies the archive and keeps the tool in its own folder. There’s no system-wide install. If you skip the download or your connection drops, you can still play, watch the films, listen to the music and save WAV files.

We checked all nine Deck upgrade and rollback paths with test pilots, ran the maintenance menu on Linux and tested Windows Setup with and without FFmpeg. Steam shortcut changes were tested with temporary libraries. We’d love to hear how it goes on a physical Deck.

This is a **prerelease**. [2.1.1 remains the stable download](https://github.com/CoderBananna/strike-commander-flight-deck/releases/latest). You’ll need your own copy of Strike Commander. Game files, ROMs, recordings and FFmpeg aren’t bundled.

[Previous preview and Cinema notes](https://github.com/CoderBananna/strike-commander-flight-deck/releases/tag/v2.1.2-preview.8) · [FFmpeg builds](https://github.com/CoderBananna/strike-commander-flight-deck/blob/v2.1.2-preview.9/docs/engine/media-exports.md) · [Report a problem](https://github.com/CoderBananna/strike-commander-flight-deck/issues)

## 2.1.2 Preview 8 · Cinema, wheel feedback and radio calls through the grips

**Wheel feedback is on by default.** Give mission 1B a crack. You’ll feel a little tick as you lift off, a click when the gear locks up, a firmer clunk when it locks down and a bump on touchdown.

### Steam Deck and Linux

Already running Flight Deck 2.1.1 or an earlier 2.1.2 preview? Finish your flight, close Flight Deck and leave Steam running. In **Desktop Mode**, paste this into **Konsole**.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.8/Flight-Deck-Preview-8.sh | bash
```

Choose **Install Preview 8**. The installer backs up your folder and restarts Steam. Open **Strike Commander - Flight Deck** in your Steam library. Look for **PORTABLE 2.1.2 TEST 8** on the blue menu.

- To turn wheel feedback off, highlight **Wheels and landing gear**, press **A**, then confirm your flight to save the change.
- To go back, run the same command again and choose **Return to stable 2.1.1**.
- First time installing Flight Deck? Extract the [Steam Deck ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.8/Flight-Deck-2.1.2-preview.8-Steam-Deck.zip) and run **Setup.sh** in Desktop Mode. Use **Asset Studio.sh** there for the films and music.

### Windows

Extract the whole [Windows ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.2-preview.8/Flight-Deck-2.1.2-preview.8-Windows.zip) and run **Flight Deck Preview 8 → Flight Deck.exe**. For Steam Input, exit Steam, use **Steam setup** to add or update the preview shortcut, then restart Steam. Open **Strike Commander - Flight Deck Preview 8**. Windows previews share a test profile and keep your regular pilot separate.

Open **Launch game → Controller feedback & HUD** to change **Take-off and landing** and **Landing gear** separately. On both platforms the new wheel settings start on once, including when you upgrade. If you switch them off, they stay off.

### What else has changed since Preview 7

- **Cinema** plays 16 films from Strike Commander and Tactical Operations. Try **Asset Studio → Cinema → Air intercept**. The CD game handles the colours, fades, speech, effects and music. Give it a moment to prepare the film. You can pause, scrub back, go full screen or open **Inspect** to see how it was put together.
- **Music and Cinema** let you choose AdLib, MT-32 or CM-32L. AdLib works straight away. For Roland, drop your ZIP or both ROM files into Studio. On Windows there’s a music dropdown and a **How to install ROMs** guide in Launch options.
- **Personal exports** let you save music as WAV or MP3 and films as MP4. MP3 and MP4 need FFmpeg on your PATH. Playback and WAV work without it.
- **Radio calls through the grips** is an optional Windows experiment for the 2026 Steam Controller. Turn the controller on, then tick the box in **Controller feedback & HUD**. Leave speech on and give your wingman an order. You’ll hear the reply as usual and feel the voice in both grips. This feature doesn’t work on the Deck’s built-in controls.
- If you open Flight Deck outside Steam, the launcher lets you know why buttons or rumble might be missing.

### What we checked

All 16 films reached the end on each of the three sound cards on Windows. We tested the Windows settings, the portable menu and the Deck upgrade and rollback using test profiles. The wireless Steam Controller radio worked in flight on Windows. We’d love some feedback on how it all feels on a physical Deck.

This is a **prerelease**. [2.1.1 remains the stable download](https://github.com/CoderBananna/strike-commander-flight-deck/releases/latest). You’ll need your own copy of Strike Commander. Game files, recordings and Roland ROMs aren’t included.

[Cinema notes](https://github.com/CoderBananna/strike-commander-flight-deck/blob/v2.1.2-preview.8/docs/engine/cinema.md) · [Wheel feedback](https://github.com/CoderBananna/strike-commander-flight-deck/blob/v2.1.2-preview.8/docs/engine/countermeasures.md#afterburner-lift-off-and-landing-gear) · [Grip radio and credits](https://github.com/CoderBananna/strike-commander-flight-deck/blob/v2.1.2-preview.8/docs/engine/grip-radio.md) · [Report a problem](https://github.com/CoderBananna/strike-commander-flight-deck/issues)

## 2.1.1 · Pick a flight from the couch

- Use the D-pad or joystick hat to move the highlight in the SteamOS launcher. A or button 1 selects. B or button 2 goes back. Try buttons 3 and 4 on a stick without a hat.
- Select a mission, graphics, flight input, roll response, controller cards, input test, handbook or updates. The old shortcuts still work. Choose Launch options to fly.
- The SteamOS launcher reads the selected controller directly when Proton exposes the buttons. The extra menu mapping stops when you confirm a flight. Steam Input still supplies the in-flight gamepad layout.
- Windows Setup installs the same files as the ZIP for your account, adds a Start menu entry and offers a desktop shortcut. It runs offline and keeps the previous installation on upgrade.
- We tested the installer against temporary folders and replayed 60 DOS menu sequences. Physical testing on Steam Deck, Steam Machine and individual controllers is still needed.

## 2.1.0 · Choose your flight controller

I reckon you should be able to leave the joystick plugged in when you sit down on the couch with a controller. If you’ve got one connected, just play. If you’ve got a couple, choose which one flies the aircraft.

- On Windows, open **Control mappings**. Pick a stick or use **Press to identify**. Flight Deck remembers your choice and keeps each stick’s calibration separately.
- On Steam Deck, press a button on the controller you want when Proton sees more than one. Your last choice is highlighted next time. Run **Choose controller.sh** in Desktop Mode to adjust a single stick.
- Added DualShock 4, DualSense and Switch Pro layouts for Joystick and Keyboard, plus presets for the T.16000M FCS, T.Flight HOTAS X and a generic USB joystick.
- Pick any diagram to view or print, even if the controller is unplugged. There are 11 printable diagrams. The Logitech Extreme 3D Pro is on page 5.

The new presets have passed software checks. Physical flight tests are still needed. Steam can present several controllers as identical Xbox pads, and other controllers can still send keyboard commands.

## 2.0.5 · The Logitech joins the controller cards

I wanted to sit the diagram beside the stick and see which button did what without hunting through a list. The six buttons on the base are laid out just as you see them from above.

On Windows, plug in the Extreme 3D Pro, open Control mappings and choose Joystick. With the Logitech profile ticked, View controls opens straight to your stick. Choose Flight for the usual commands, Hold 12 for the extras or Diagram to print the colour card.

Both downloads now include the same controller picker as the website, updated setup instructions and all five printable diagrams. The Logitech is on page 5. You can look up the card on Steam Deck, but the joystick profile runs on Windows only.

## 2.0.4 · Logitech Extreme 3D Pro on Windows

I've had the Extreme 3D Pro out for a fly. You can look over your shoulder with the hat, twist the grip for rudder and push the throttle past halfway for afterburner.

Plug it in, open Control mappings and choose Joystick. Hit Print diagram and sit the sheet beside the stick. The six buttons on the base are drawn as you see them from above. Hold 12 for the extra commands.

## 2.0.3 · A separate shortcut on Steam Deck

If you went looking for Flight Deck under Non-Steam on your Deck, you’d have had a job finding it. We’d given it a shortcut on Windows and hooked it up to the original game on the Deck.

Run the Deck installer again and choose **Yes**. You’ll find **Strike Commander - Flight Deck** under **Library → Non-Steam**. The original **Strike Commander** entry is there when you fancy flying the game as it came.

Setup restores launch options and controller settings it recognises from earlier installs. It leaves your own changes alone. The shortcut starts Proton itself and keeps a separate Proton folder. The one-line installer now closes Steam during setup and reopens it afterwards if it was running.

We tested the upgrade with simulated Steam folders. We still need to give the new shortcut a run on a physical Deck.

## 2.0.2 · Using your original CD

Someone on the forums asked how to get their original CD working. By the time I’d written out which files to copy and what to rename, I figured we might as well get Flight Deck to do it.

On Windows, open **Settings → Import original CD**. Choose a drive or a compatible image. Flight Deck saves a local ISO, sets up DOSBox and selects the game folder. **CD setup manual** has the instructions if you’d like to do it by hand.

We tested the ISO and raw image imports, including switching back to Steam. Reading a physical CD still needs a hardware test. Steam Deck still uses the Steam edition.

We’ve also added a bit more about how we scripted Operation Southwind and recorded the radio calls.

## 2.0.1

Typos and spelling fixes.

## 2.0.0 · Operation Southwind

Southwind was our first crack at a custom campaign. We scripted the opening mission so that blowing up the radar brought in two MiG-29s. We recorded our own radio calls and put the warning from Strike Base on that same trigger. Win the fight and you’re back on escort duty. Lose it and you’re off to the fuel depot.

- Reworked Windows around a full-screen home screen, pre-flight options, controller diagrams, save generator, mission tools and the flight library. Added GOG discovery and detection of separately downloaded extras.
- Combined managed Windows Steam entries into **Strike Commander - Flight Deck**. Refresh integration with Steam closed to migrate. The shortcut keeps the chosen steering layout. The original Steam game and personal layouts stay in place.
- Built Asset Studio for local objects, original cinematics, maps and mission edits. Added a mission designer for 11 regions, objectives, reinforcement triggers, radio recordings and voiced briefing and debrief maps. Added a first-mission guide and contextual help.
- Added the four-mission Operation Southwind example and a campaign editor. Routes follow the game’s result. Squad finances, aircraft losses, pilot casualties, repairs and stores persist in a saved campaign. Automatic inspection reads 24 aircraft systems during flight.
- Added experimental access to Rémi Léonard’s independent NeoSC project on Windows. Continue mission may exit unexpectedly. NeoSC has separate saves, input and campaign support.
- Added a Steam Deck Desktop Mode viewer and editor. Use Windows to fly custom missions. Physical Steam Deck testing remains pending.
- Updated the shared handbook, screenshots, trailer and engine notes.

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

## Before 1.0

These were private test builds. We named them after the question we were trying to answer. The first public release came later, with 1.2.0.

### The twelve shots that started it

[Harr-Nuta’s first fix](https://www.gog.com/forum/strike_commander/missile_gullibility/post10) got us started. We recovered the F1.4 flight executable from the original eight-disk floppy set and compared it with the Steam CD edition. Then we flew the same twelve Training shots against one Veteran F/A-18 at 25,000 feet. Six AIM-120s, six AIM-9Ms, one missile per flight.

The stock CD game credited **one kill in twelve**. The floppy game credited **seven** with the same firing delays and **eight** when we matched the launch ranges instead. From then on we kept track of *which* shots matched. A match means the two debriefs agreed on whether the player earned a kill. A missile could hit and still leave the aircraft flying.

### Floppy Timing, Balanced and Awareness

- **Floppy Timing** restored a limit on how often pilots could release countermeasures. The CD game still rolled for pilot skill, but the next check always gave permission. On floppy, even a failed attempt reset the pilot’s timer.
- **Balanced** tried making some computer-controlled decoys less persuasive. Both early builds scored five kills, yet the CD pilot still knew about all twelve launches.
- **Awareness** traced that warning to the launch routines. For player-fired missiles, we replaced the instant notification with the pilot’s four-second search and skill check. The Veteran now spotted three missiles, just as on floppy. He spotted three *different* missiles.

### Proximity, Flight Timing and Aircraft

The proximity fuse already had the same radius in both editions. The difference was in a second check that predicted whether the missile and aircraft could meet during the next movement step. We restored the more precise distance calculation and corrected a blast-damage lookup that could use the wrong component’s remaining strength.

**Proximity** scored eight kills, one more than floppy, but matched only **5 of 12** outcomes. The steering and acceleration routines agreed when we gave them identical inputs. We raised the DOSBox budget from 25,000 to 26,500 fixed cycles, then followed the *aircraft*. The CD F/A-18 spent its first few updates using the wrong air density for its altitude. Correcting that and its opening throttle behaviour brought **Aircraft** to **10 of 12**.

### Evasion, Sequence and Live Clock

- **Evasion** got the pilot to brake and roll as soon as he recognised a threat. Agreement fell to **7 of 12**. We needed to know why he was seeing different missiles in the first place.
- **Sequence** found the same random-number arithmetic in both games. By update 100, the floppy had advanced 303 places in the sequence and our CD build had advanced six. We restored the order of the pilot’s searches and skill checks. That gave us **9 of 12** on the live clock and **12 of 12** in a diagnostic run supplied with the floppy’s recorded time steps.
- **Live Clock** let the game measure its own elapsed time again. Both editions had the same 25-update-per-second ceiling. The work done between clock readings differed. Compensating for that timing in normal play matched **11 of 12** with no replay. The extra kill was shot 11.

### Shot 11 and the AdLib driver

We went back to shot 11, an AIM-9M, and lined up the launch clock and the random numbers. At the end of update 22, both games were at simulation tick **4,379**, exactly **1,404** draws into the random sequence. One update later the floppy was a tick ahead. Each simulation tick represents 1/256 of a game second.

**It was the music.**

The floppy game was counting time spent servicing the Miles AdLib music driver as part of the simulation interval. In a separate instrumented run, five calls to the driver took **8,427 hardware timer counts**, about **7 milliseconds**. That was enough to cross the boundary between a ten-tick step and an eleven-tick step.

The CD game spent just 152 hardware timer counts on music in that same interval. Two updates later it spent 8,791. Both games had to do the work. They did it at different points in the flight.

We repeated the shot with just that music callback suspended from the moment we pressed fire. Here’s what happened on update 23.

| Test build | Music callback | Simulation ticks advanced | Ending tick |
| --- | --- | ---: | ---: |
| Floppy F1.4 | Running | 11 | 4,390 |
| Floppy F1.4 | Suspended | 10 | 4,389 |
| CD with Live Clock | Running | 10 | 4,389 |
| CD with Live Clock | Suspended | 10 | 4,389 |

**Music Timing** gave the driver a 100 ms head start and preserved the longer step under specific conditions. The clocks and random draws stayed together through update 25, then split again at 26. **Both aligned CD runs missed**, just as the floppy did. That isolates the cause of a timing difference without proving what caused the extra kill in the original run.

We took the experiment back to the original launch inputs. Agreement fell from **11 to 8** on the twelve F/A-18 shots and rose from **14 to 15** on twenty shots against ten other aircraft.

We kept **Live Clock**. The AdLib finding explained one tick in this sound configuration. It didn’t explain every missed missile. Flight Deck leaves the music driver alone. You don’t need to turn the music off.

[Update-by-update measurements](https://github.com/CoderBananna/strike-commander-flight-deck/blob/main/docs/engine/adlib-isolation.csv) · [Music callback timings](https://github.com/CoderBananna/strike-commander-flight-deck/blob/main/docs/engine/adlib-probe.csv)

### Airframes, Sidewinder and Seeker

- **Airframes** expanded Training to 32 shots across 11 aircraft types. The A-10 exposed a problem in the CD component table. Its flight controls (`FLCS`) could overwrite the engine record. Repairing that lookup alone restored both A-10 kills in the test copy. Across the full set, 29 of 32 kill outcomes matched floppy.
- **Sidewinder** began with a real complaint from the first campaign mission. The C-130 escort gave us six AIM-9Js. Two damage checks covered the AIM-9M and AIM-120 we’d tested in Training and missed the J. We added it to both.
- **Seeker** separated radar selection from infrared lock. Both editions could show a MiG on radar and let you fire without an assigned target. We tested the escort’s cruise power and kept the original seeker rules. The revised build matched 11 of 17 debrief outcomes in the opening mission. Formation position and friendly contacts could still change what the same presses of **T** selected.

### Late Campaign and the road to Flight Deck

We followed the player into the F-22. The missile fixes followed too. In the final mission, nine CD loadout records were eight bytes out of place. Correcting Prideaux’s record restored his flares and chaff. He used them in all six matched trials, compared with none on the CD loadout. That became the launcher’s **CD / Floppy** choice.

For the Windows preview we moved the component repair into aircraft loading and separated flight-control damage from engine damage. All **1,560** controlled F-16 and F-22 damage comparisons agreed with floppy. We also checked all 46 original and 30 Tactical Operations mission starts and tested ground weapons separately. Twelve of fourteen ground-attack results matched the stock CD game. Two Maverick shots still differed, one in each direction.
