[![Strike Commander • Flight Deck. Just want to play? Click here for downloads and setup.](docs/flight-deck-start.jpg)](https://coderbananna.github.io/strike-commander-flight-deck/)

**[Head straight to the Flight Deck website](https://coderbananna.github.io/strike-commander-flight-deck/)** for the Windows, SteamOS and Linux downloads. Pick your system and we’ll walk you through the setup, right down to which button fires the missiles. You’ll need your own copy of *Strike Commander*.

You can skip the rest of this page unless you’re curious how a fix for the Sidewinders turned into a launcher, a mission editor and a music player. :)

# Strike Commander • Flight Deck

Flight Deck lets you fly *Strike Commander* and *Tactical Operations* with modern controllers, the community missile fix and optional longer-range scenery. Practise any of the 76 missions with a separate pilot or have a go at writing your own.

[Pilot’s manual](https://coderbananna.github.io/strike-commander-flight-deck/manual.html) · [Controller cards](https://coderbananna.github.io/strike-commander-flight-deck/controls.html) · [Mission index](https://coderbananna.github.io/strike-commander-flight-deck/missions.html) · [Engineering notes](https://coderbananna.github.io/strike-commander-flight-deck/engine.html)

Community project by **GraveGambit**. Thanks to [the GOG community and everyone who helped](https://coderbananna.github.io/strike-commander-flight-deck/history.html#credits), Fabien Sanglard, [Rémi Léonard and the libRealSpace team](#rebuilding-realspace), Frank Savage and the original team at Origin.

## 2.1.4 · Give the MT-32 another listen

I was choosing weapons on the Steam Deck and reckoned the MT-32 was missing notes. We ran the same trip from the base to the weapons screen twice. Five sounds got cut short the first time. Once we gave the Roland emulator a bit more room, the whole lot played through. :)

The fix works with the **MT-32 and CM-32L** in the game, Cinema and Asset Studio’s music player on Windows and SteamOS. If you’ve already set up your ROMs, just update and fly. [Here’s what we found across all 197 tracks.](docs/engine/music.md#why-the-music-could-drop-out-at-the-base)

## Controller feedback

I had to turn the sound down and put my ear up to the Steam Deck to work out whether the bloody thing was rumbling. :) We tried all eight effects on an LCD Deck and gave the cannon, take-off and gear going up a longer kick.

**Already flying on the Deck?** We’ve kept your settings. Highlight **Rumble strength**, press **A** until you see **Auto** and start a flight to save it. If you always want the built-in pads, choose **Deck pads**.

**[Rumble Lab](docs/engine/fixer-upper.md)** lets you test a controller, check the buttons and axes, and tell us what you felt. On Windows, open **Settings → Rumble Lab**. On SteamOS or Linux, run the installer and choose **Rumble Lab and diagnostic reports**. It’s an optional download. You can read the report, copy it or send a photo of the QR code. Nothing gets uploaded automatically.

## [Watch Flight Deck 2.1.2 in action · 1:31](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html)

I reckon I’ve got my 30 lawns’ worth. Billy now yells “Incoming missile!” through the grips of my Steam Controller. :)

| [Radio and rumble · 0:56](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=56) | [Roland music · 1:12](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=72) | [Cinema · 1:21](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=80.8) |
| --- | --- | --- |
| [![Radio calls through the grips](docs/assets/intercept-radio.jpg)](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=56) | [![Main menu theme on the MT-32](docs/assets/intercept-music.jpg)](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=72) | [![The opening dogfight](docs/assets/intercept-cinema.jpg)](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html?t=80.8) |

- **Controller feedback.** Feel the cannon fire, drop a flare or bring the wheels up. You can switch the effects on and off. Radio through the grips needs a 2026 Steam Controller on Windows. On the Deck, try the experimental **Test Deck pads** in Asset Studio.
- **Asset Studio → Music.** Play the main menu theme and swap sound cards halfway through. AdLib works straight away. For MT-32 or CM-32L, drop your own ROMs or ZIP into Studio or use **Flight Deck - Roland setup** on the Linux desktop. Pick the in-game sound card separately in the launcher.
- **Asset Studio → Cinema.** Replay the films with your choice of music. Open **Inspect** to see how the team at Origin put the scenes together.

[Music and rumble setup](https://coderbananna.github.io/strike-commander-flight-deck/manual.html#sound) · [All 11 controller cards](https://coderbananna.github.io/strike-commander-flight-deck/controls.html) · [Pekka Leppaluoto’s soundtrack research](https://www.youtube.com/watch?v=1Rn_uXZdNOA)

## Still got your original CD?

Someone on the forums asked how to use theirs. I got as far as explaining why you had to rename SCCD.DAT to SCCD.EXE and thought, hang on, we can do that for you.

On Windows, run Setup or extract the ZIP. Open **Settings → Import original CD**. Choose **Read CD** or **Choose image**. Flight Deck checks the data track, saves an ISO and sets up DOSBox. Once it’s finished you can put the disc away.

We’ve tested a compatible ISO and a raw image. We still need to test a physical drive. Other pressings may differ. The [CD setup manual](https://coderbananna.github.io/strike-commander-flight-deck/CD.html) covers the supported formats and the old-fashioned way of doing it by hand.

## Operation Southwind

Southwind was our first go at scripting a custom campaign. I wanted two MiGs to turn up when I blew up a radar station. Once that worked, we recorded our own radio calls and put the warning from Strike Base on the same trigger.

Open **Campaigns** and fly *Silent Relay II* on Windows. Win and you’ll be flying escort next. Lose and Strike Base sends you after the fuel depot. Either way, try to bring the F-16 home in one piece. You’re paying for the repairs.

[![The new full-screen Flight Deck launcher](docs/launcher-analogue.png)](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html)

- **[Make a mission](https://coderbananna.github.io/strike-commander-flight-deck/manual.html#designer)**. Place aircraft, buildings and fly-through zones. Trigger reinforcements, record a radio warning and write the briefing and both debriefs.
- **[Link a campaign](https://coderbananna.github.io/strike-commander-flight-deck/manual.html#campaigns)**. Pick the next mission for each outcome. Try the [two-flight example](studio/Lights%20Out.campaign.json) in the Examples folder. Save and resume the squadron’s progress or share a fresh start.
- **Asset Studio** plays the CD films and soundtrack and opens models, terrain and a workshop for existing missions. Keep the launcher open and save your projects as JSON before closing the browser tab.
- **Windows** flies custom missions in a separate profile. Southwind carries cash, pilots, jets and remaining stores forward, with automatic inspection of 24 systems. The full-screen launcher handles Steam and GOG detection, one Steam shortcut and optional access to Rémi’s separate NeoSC rebuild.
- **Steam Deck** keeps its gamepad menu and original campaigns. Open **Strike Commander - Asset Studio** from Steam or the desktop to view, create, preview and export. Play custom flights on Windows. The new trackpad pulses still need a hands-on check.

| Mission designer | Campaign routes |
| --- | --- |
| [![Silent Relay II in the editor](SC-Deck/Designer.jpg)](SC-Deck/Designer.jpg) | [![Operation Southwind branches](SC-Deck/Routes.jpg)](SC-Deck/Routes.jpg) |

**Fly the trailer pass.** Import [Intercept.json](studio/Intercept.json) into Mission designer. Press W, T, K and Y once in the cockpit. F1 looks forward again. [Watch the uncut flight](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.0.0/Flight-Deck-2.0.0-Dogfight.mp4).

## See what changes

[![Comparison slider showing the same airborne scene with the original grey horizon and the extended textured landscape](docs/scenery.gif)](https://coderbananna.github.io/strike-commander-flight-deck/)

**[Drag the comparison slider](https://coderbananna.github.io/strike-commander-flight-deck/#compare)** · [Watch the trailer](https://coderbananna.github.io/strike-commander-flight-deck/trailer.html)

- **Enhanced scenery** renders the 3D world at 1280 × 800 and draws terrain farther out using your own game files. The cockpit, menus and effects retain the original artwork. Compare in flight with **Ctrl+F12**.
- **Missiles and damage** use fixes informed by comparisons with the original floppy game. Enemy pilots still evade missiles. You still need a good lock.
- **Logitech Extreme 3D Pro on Windows** — Plug it in and select **Joystick** in **Control mappings**. Twist for rudder and use the hat to look around. [Print page 5 of the controls guide](docs/Flight-Deck-Controls.pdf#page=5).
- **Steam Input** supports keyboard steering and proportional joysticks. Choose from 15 layouts for Steam Controller, Steam Deck, Xbox, DualShock 4, DualSense and Switch Pro. [View the controller diagrams](https://coderbananna.github.io/strike-commander-flight-deck/controls.html) or [print all 11 cards](docs/Flight-Deck-Controls.pdf).
- **More than one controller plugged in?** In Windows, open **Control mappings** and use the list or **Press to identify**. On Steam Deck, press a button on the controller you want when Proton sees several devices. With one connected, carry on as usual.
- **Flight sticks** include the Logitech, Thrustmaster T.16000M FCS and T.Flight HOTAS X. Try **Generic joystick** for other USB sticks. The new gamepad and stick presets have had software checks and still need hardware flight tests. Drivers can change the axis order and Steam may present different pads as the same Xbox device.
- **Jump to Mission** opens briefings and standalone practice flights. **Save Game Generator** creates or copies pilots, with control over progress, cash and nine stores.
- **Original graphics are the default.** The scenery experiment uses more CPU and a separate DOSBox core. It leaves the game installation and the simulation patch alone. Turn it off before launching to go back to the bundled game DOSBox.

### Switch the graphics

| Platform | Campaign and practice |
| --- | --- |
| Windows | Choose **Launch game** or **Jump to Mission**, tick **Enhanced scenery** and choose **Start flight**. The launcher remembers the choice. |
| Steam Deck | Use the Flight Deck shortcut and 64-bit Proton. Press **L1** or **comma** on the home screen before launching or picking a mission. Each session starts with original graphics. |

**Distant buildings** is a second, optional preview. It can show a static building after the game has destroyed it. Targeting and collision distances stay the same. A short pause can remain when an external camera loads. Enhanced sessions start full screen on Windows and Steam Deck. **Alt+Enter** switches between full screen and a window. **Ctrl+F10** releases the mouse.

All 147 paired graphics tests kept the same launch ticks, tracks, damage records and outcomes as standard Flight Deck. All 76 practice missions reached flight on Windows. These tests cover mission starts and selected encounters. Full campaigns and physical Steam Deck use remain unverified.

## Installation reference

**[Windows Setup](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.4/Flight-Deck-2.1.4-Windows-Setup.exe?download=1)** · **[Windows ZIP](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.4/Flight-Deck-2.1.4-Windows.zip)** · **[Download for SteamOS and Linux](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v2.1.4/Flight-Deck-2.1.4-Steam-Deck.zip)** · [All releases](https://github.com/CoderBananna/strike-commander-flight-deck/releases) · [Printable controls](docs/Flight-Deck-Controls.pdf)

On Windows, import a compatible original CD or use the CD edition from [Steam](https://store.steampowered.com/app/3067110/) or [GOG](https://www.gog.com/en/game/strike_commander). For the store editions, run the game once and close it. Allow about 600 MB for the launcher and profile, plus about 650 MB if you fly Studio missions. No floppy disks required. Leave **Experimental manoeuvres** off for normal play.

## Windows

1. Run **Windows Setup** for a Start menu entry and optional desktop shortcut. Alternatively, extract the Windows ZIP to a permanent folder outside the game installation.
2. Open **Flight Deck.exe**. Under **Settings**, choose **Import original CD**, **Find Steam**, **Find GOG** or **Browse**.
3. Open **Control mappings**. Choose **Keyboard** for keyboard controls or **Joystick** for a proportional stick. Choose **Launch game → Start flight**. Both modes share your Flight Deck pilot and saves.

One Windows app handles both control modes and remembers your choice when opened directly. The launcher and installer are unsigned. Flight Deck requires .NET Framework 4.8. No Python or administrator access is required.

### Add Flight Deck to Steam

Exit Steam fully. Open **Flight Deck.exe** directly and select **Control mappings**. Choose **Joystick** for a proportional stick or **Keyboard** for arrow keys. Open **Steam setup**, check the account and choose **Apply integration**. Restart Steam and play **Strike Commander - Flight Deck**. GOG owners can use Steam Input this way too.

**Upgrading?** Close the game and launcher. Back up your profile. Run Setup again for a wizard install or extract the new ZIP over your portable copy. If you’ve switched folders, refresh Steam setup to point to the new launcher. With Steam closed, use **Steam setup → Refresh integration** to combine the old managed Keyboard, Joystick and NeoSC shortcuts. The original Steam game stays in your library. Keep Steering and Scenery beside the launcher.

Steam loads one layout at a time. To change modes, exit Steam, open Flight Deck directly, choose the mode and refresh integration. The original two-grip Steam Controller uses Keyboard. For personal layouts, untick **Use matching Steam Input profile** in Launch options. **Remove integration** restores previous managed settings with Steam closed.

**Can’t check for updates on 1.7.1 or 1.7.2?** [Get the Windows ZIP from the project website](https://coderbananna.github.io/strike-commander-flight-deck/#download) and upgrade using the instructions above. Version 1.7.3 fixes the Windows connection issue.

## SteamOS and Linux

### Install or repair with one command

On SteamOS, open **Konsole** in Desktop Mode. On another Linux desktop, open a terminal. Full hardware testing is still pending on Steam Deck and Steam Machine.

Back up your pilot if you’re upgrading. Run your Steam copy of Strike Commander once, then close your games and leave Steam open.

```bash
curl -fsSL --connect-timeout 15 --retry 2 https://coderbananna.github.io/strike-commander-flight-deck/install.sh | bash
```

[Read the installer](site/install.sh). It checks for an existing copy before downloading the game kit. If there’s more than one Steam client or account, pick the one you use for Strike Commander. Choose **Joystick** or **Keyboard**. Setup asks before closing Steam and starts it again if it was running.

In Steam, open **Library → Non-Steam** and launch **Strike Commander - Flight Deck**. The regular **Strike Commander** entry runs the original game without the Flight Deck fixes.

Leave forced compatibility off. The shortcut starts Proton itself. Use the **D-pad or hat** to move, **A or button 1** to select and **B or button 2** to go back. Without a hat, try buttons 3 and 4. Check the stick or choose **Flight input**, then **Launch options** and press **A** to fly. **L3** still picks a mission, **R2** shows the controls and **R5** opens help.

### Already installed?

Run the command again or open **Manage Flight Deck.sh** in the SC-Deck folder after your first web install, repair or update with this script.

The version shown when the menu opens is the one you have installed.

- **Update from GitHub** downloads the latest stable kit and checks its SHA-256 digest.
- **Repair** keeps your current version and uses local files and your original game.
- **Check** looks for the original game, Proton, the shortcut and controller layouts, then verifies your private game files. Choose **Exit without changes** when you’re done.
- **Remove from Steam** disconnects the managed shortcut and bindings. **Uninstall** asks whether to keep a dated backup or delete the kit and its saves. Shared templates and Proton files stay put.

Short on space? For updates and repairs, choose **Keep one installation**. Setup needs room for a temporary copy while it checks your game and saves. Once setup succeeds it removes the spare copy it just made. Choose **Keep a dated backup as well** if you want to keep the previous version. Earlier backups stay put. Older installers, including Preview 11, keep a dated copy automatically.

**Already got a few spare copies?** Run the Konsole command above and choose **Clean up old backups**. Pick a dated copy or all the listed copies, check the estimated space and confirm. Steam can stay open. Your current installation and pilots stay put. Setup saves the old pilots and Roland files separately beside the kit in a folder starting with **SC-Deck-saved-files-**. Check the paths in Konsole before confirming if you’ve stored anything else in a backup.

The option appears when setup finds dated backups beside your installation. You can use it straight away with 2.1.2. To refresh the offline menu as well, run **Repair** from the web installer and choose **Keep one installation**.

If you see **temporary failure in name resolution** before the menu appears, check Wi-Fi and try opening the project website in your browser. You can open the local manager offline. On older installations, quit Steam and run **Setup.sh** from the existing SC-Deck folder. If the kit itself is incomplete, choose **Update** once you’re back online.

### Other Linux desktops

We look for Steam, rather than guessing how you installed it from the name of your distro. The installer checks Valve and Debian folders, XDG data, Flatpak and Snap, then reads Steam’s library list for SD cards and other drives. With native Steam the usual folder is `~/SC-Deck`. For Flatpak and Snap we use the app’s data folder. We don’t change sandbox permissions. External libraries must already be accessible to Steam.

For a custom folder, save [install.sh](https://coderbananna.github.io/strike-commander-flight-deck/install.sh) and run it with `bash install.sh --steam "/path/to/Steam" --game "/path/to/Strike Commander"`. Use `--folder "/path/to/SC-Deck"` to find a kit you moved. The Steam client folder contains userdata. The game folder contains STRIKE.EXE.

The desktop menu uses KDialog, Zenity or the terminal. We’ve tested the folder layouts with simulated installs. Bazzite, Pop!_OS, CachyOS and SteamOS still need hands-on testing. Flatpak and Snap discovery doesn’t guarantee a game will launch inside the sandbox.

### Manual ZIP installation

1. In Desktop Mode, exit Steam fully. Extract the Steam Deck ZIP into Home. When upgrading, keep your existing `SC-Deck/profile` folder.
2. Open **SC-Deck** and run **Setup.sh**. If it opens in an editor, run `bash "$HOME/SC-Deck/Setup.sh"` in Konsole.
3. Choose automatic integration, then **Joystick** or **Keyboard**. Restart Steam and select **Strike Commander - Flight Deck** under **Non-Steam**. Use the D-pad and **A** to open **Launch options**.
4. To change modes or restore previous settings, exit Steam and run **Integrate.sh** again.

If you have custom launch options or prefer manual setup, see [the Deck instructions](SC-Deck/START%20HERE.txt). The installer preserves custom controller settings. Select **Strike Commander - Controller to Joystick - Steam Deck** or **Controller to Keyboard** in Steam if needed.

The kit uses Python 3.8+, Proton and the DOSBox supplied with your game for the menu and original graphics. Enhanced scenery starts a second Windows program through the same Proton prefix. Keep SC-Deck in place. The private DOSBox copy uses the same steering filter as Windows with fixed recommended calibration. In Joystick mode press **Y** before launch to choose Steady roll or Full roll. Both keep full pitch travel. [Alternate shortcut and Windows preparation](SC-Deck/Read%20me.txt) are available. Tested with DOSBox, simulated input and mock Steam folders. Physical Steam Deck and SteamOS testing are still pending.

### Library artwork on both platforms

Windows uses available local Steam artwork for the shortcut. The Deck keeps the original game artwork by default. To download [community artwork for Strike Commander](https://www.steamgriddb.com/game/5247485), enter a [personal SteamGridDB API key](https://www.steamgriddb.com/profile/preferences/api) during integration. The key is used for that session only. Custom artwork takes priority. On Windows, open the original game page in Steam to populate its cache, exit Steam and choose **Refresh integration** to fill missing images.

![Flight Deck on DOSBox showing the input check and main menu](docs/portable.png)

## What’s in the launcher?

| Feature | Windows | Steam Deck |
| --- | --- | --- |
| Campaign | Launch game | A |
| Graphics | Enhanced scenery and Distant buildings | L1 or comma before launch |
| All 76 missions | Jump to Mission | L3 |
| Full briefings and maps | In the mission browser | Briefings.sh in Desktop Mode |
| New or copied campaign save | Save Game Generator | Save Game Generator.sh in Desktop Mode |
| Controls and printing | View controls or Print | R2 |
| Manual, changes and results | Manual & changes | R5 or K |
| Final opponent’s loadout | CD or Floppy | X |

The loadout switch only changes the final duel. Both choices include missile, decoy, proximity, live clock and damage fixes. Use **Alt+O → Gameplay** for Enemy Intelligence.

The Windows manual includes a separate [project history](docs/JOURNEY.md) and opens offline in your browser. On Deck, use **X** to turn pages, **B** to return, or open **Manual.html** in Desktop Mode for the full guide. Printing uses the desktop browser. Direct DOSBox shortcuts can display the cards. Open **Controls.html** to print outside the game.

## Jump to Mission

Pick any of the **46 Strike Commander** flights or **30 Tactical Operations** flights, including alternate branches. Search by code, location, aircraft or objective on Windows. On Deck, press **L3**, cycle with **X**, press **A** to select and **A** again to fly. These are standalone cockpit starts with preset stores. The campaign option still uses your real saves.

The briefing shows your aircraft, loadout, tactical advice, known payment and scripted contacts. Counts include friendly aircraft and later waves. Windows reads 45 zoomable maps from the matching Steam Playtesters’ Guide in your game’s Extras folder. Mission 12B and the expansion use navigation plots from the game. The launcher works without the PDF. On Deck, run **Briefings.sh** in Desktop Mode to open the searchable companion and use its mission codes in the DOS menu.

![Mission browser showing the Mauritania escort briefing and map](docs/missions.png)

## Save Game Generator

Choose **Strike Commander** (.SAV) or **Tactical Operations** (.TO1). On Windows open **Save Game Generator**. On Deck run **Save Game Generator.sh** in Desktop Mode after setup.

1. Start a pilot or copy a compatible save. Name it and choose a callsign.
2. Enter cash in dollars, from $0 to $999,999,000 in steps of $1,000. Set the nine weapon counts as needed.
3. To change just your funds or supplies, choose **Keep saved progress and story choices**. Picking a mission creates a fresh checkpoint with the pilot details, money and stores you entered. Previous outcomes, roster changes and story flags are reset.
4. Choose **Create new save**. Open the matching campaign and use **Load Game** with the short DOS filename shown. Your original stays intact. Keep the .fdname file with the save to retain its full label.

There are **45 main campaign checkpoints and 30 Tactical Operations checkpoints**. 14B starts automatically after a successful 14A. For 14B alone, use Jump to Mission. On 5A select the truck to leave for the strike base. Some briefings ask you to select a wingman.

![Tactical Operations save generator with campaign cash, mission and inventory controls](docs/generator-to.png)

## Controller diagrams

[Print the five-page PDF](docs/Flight-Deck-Controls.pdf) · [Steam Controller](docs/triton.svg) · [Steam Deck](docs/neptune.svg) · [Xbox](docs/xboxone.svg) · [Original Steam Controller](docs/steamcontroller_gordon.svg)

Windows **View controls** and **Print** open the diagram for the detected controller. On Deck run **Controls.sh** in Desktop Mode. If detection picks the wrong device, choose it in **Controls.html**. Select **Flight** or **Hold** for the individual commands and keyboard equivalents. On Steam hardware touch either pad, slide and click. With a right stick, press it to return to the forward view. Hold L5 for the second set of controls on Deck and the four-grip controller.

### Check for updates

On Windows, select **Check for updates** beside Flight Library. On Steam Deck, press **R1 / RB** (keyboard **U**) on the home screen when launching through the Steam integration. Press **B** to return to your selected mission. If you launch DOSBox directly, use **Check for updates.sh** in Desktop Mode. Steam can stay open for a check.

Only a manual check contacts GitHub for the latest stable release. You can compare versions without downloading or installing anything. [Browse releases](https://github.com/CoderBananna/strike-commander-flight-deck/releases) to update when you choose.

### Controller shortcuts

Release the modifier and tap **B for Escape** or **A for Enter** on Steam and Xbox pads. On PlayStation, use Circle and Cross. On Switch Pro, use A and B respectively. The original two-grip Steam Controller uses Keyboard.

Windows saves calibration per device. On Steam Deck, use **Choose controller.sh** in Desktop Mode to show the selector for a single device. Use left or right for the stick preset and C to set the centre. The selected device steers. Other Steam Input devices can still send keys. Open **Controls.sh** to view or print a wireframe.

- **Windows** — Move the highlight with the left stick or D-pad. Use the D-pad during calibration. In Jump to Mission, press Left from the list to change campaigns or A to highlight the flight button. B goes back. Use a keyboard or on-screen keyboard to type names, paths and numbers.
- **Steam Deck** — Click the left stick (keyboard B) to open Jump to Mission. Up and Down move one flight, Left and Right move seven. Tap A to choose or B to cancel. X cycles difficulty from the main menu.

### Xbox One, Series and 360

Enable Steam Input for the game or shortcut you launch. Open its controller settings and apply the matching **Strike Commander** template under **Templates**. For an external pad on Deck, select the Xbox template for that pad. Choose Joystick for proportional steering or Keyboard for arrow keys.

**X** cycles weapons, **LT** selects the next target and **RT** fires. Hold **View** (Back on 360) and press **A** for a flare or **B** for chaff. Use **View + right stick left** for radio and **View + D-pad** to reply. Use a keyboard or mouse for text and pointer-only screens. The Xbox layouts have passed software checks and still need a physical controller test.

![Front and rear controls, face buttons, triggers and shifted commands for Xbox](docs/xboxone.svg)

## Experimental manoeuvres

**The goal is to get enemy pilots to make the same turns they would in the original floppy game.** Why does that matter for missiles? If a MiG turns earlier, your AIM-9J sees it from a different angle and distance. The same shot might lock onto another aircraft or leave the rail without a target.

In the opening C-130 escort, the MiGs have **13 manoeuvre entries on floppy and eight on CD**. The experiment partially recreates the floppy decision process. It changes the order in which pilots consider moves, adjusts how less skilled pilots score them and uses a timed follow manoeuvre to approximate one missing move.

Both modes keep the CD firing rules and all standard Flight Deck fixes. **Enemy Intelligence** and **Prideaux’s loadout** are separate settings.

### What happened in the opening escort?

In the 16 approaches from behind, the experiment matched the floppy game’s angles more closely on average, but the distances were less accurate. Across the full test, the AIM-9J had **no initial target on 13 of 17 shots**. On shot 5, for example, the floppy and standard builds both locked onto the same MiG and scored a kill. With the experiment on, the missile had no target.

| Opening escort (17 shots) | Player kills | Same initial target as floppy | Same kill credit as floppy |
| --- | ---: | ---: | ---: |
| Original floppy F1.4 | 8 | Reference | Reference |
| **Standard Flight Deck (recommended)** | **6** | **9 / 17** | **11 / 17** |
| Experimental manoeuvres | 1 | 2 / 17 | 8 / 17 |

Both experimental target matches were cases where neither missile found a target. All eight matches on kill credit were shots where neither game awarded a kill. **The experiment reproduced none of the eight floppy kills.** These results repeated on Rookie, Veteran and Ace in this encounter.

### Try it without spending campaign money

Fly **1A · Escort the C-130** once with standard AI, then repeat it with the experiment on. Watch how the MiGs turn and check which aircraft the missile locks onto.

- **Windows** — Open **Jump to Mission**, tick **Experimental manoeuvres** and select **1A**. The checkbox applies to the next launch.
- **Steam Deck** — Click **L3** to open the mission menu, press **Y** (**G** on a keyboard) to toggle the experiment and choose **1A**. Restarting the launcher restores standard AI.

Practice uses a separate pilot. Choosing **Play campaign** with the experiment on uses your normal Flight Deck saves.

[See the mission menu](docs/missions.png) · [How the AI test works](results/README.md#ai-selection) · [See all 51 comparisons](SC-Deck/Campaign%20shots.csv)

## How close is it to the floppy version?

We compared the original F1.4 game with the patched CD edition. In a controlled flight, matching kill credit means both games credited a kill or both awarded zero. It does not guarantee identical tracking or damage.

| Comparison | Standard Flight Deck |
| --- | ---: |
| Training flights with matching kill credit | 29 / 32 |
| Opening campaign shots with matching kill credit | 11 / 17 |
| Opening shots with the same initial target or absence of lock | 9 / 17 |
| F-16 and F-22 damage calculations with identical inputs | 1,560 / 1,560 |

The original game can still select friendly contacts. Confirm the target and the missile lock before firing.

[How we tested](results/README.md) · [Engine research notes](docs/engine/README.md) · [Changelog](CHANGELOG.md) · [Build instructions](BUILDING.md)

## Saves and rollback

Flight Deck verifies the original files, prepares a separate copy and imports available saves once. **Later progress stays local to Flight Deck.** Back up the whole profile with the game closed.

- Windows uses **Open saves** or `%LOCALAPPDATA%\Strike Commander Missile Fix\Flight Deck 1`.
- The portable kit uses `SC-Deck/profile`. Preserve this folder when upgrading. Never upload a prepared profile.

To play the original game, choose its usual Steam entry. If you encounter a problem, [open an issue](https://github.com/CoderBananna/strike-commander-flight-deck/issues/new) with your platform, build, mission, weapon and steps to reproduce it. Leave personal saves, account information and game files out of the report.


## How this started

I mowed about thirty lawns to buy Strike Commander as a kid. Years later, the copy I’d kept on floppy turned out to be the perfect way to answer a question about the CD game. Was it just me, or had those MiGs got very good at dodging Sidewinders?

[Read the story](docs/JOURNEY.md) · [The original GOG discussion](https://www.gog.com/forum/strike_commander/missile_gullibility/page1) · [Fabien Sanglard interviews Frank Savage](https://www.fabiensanglard.net/sc_podcast/index.html)

## Who got us started?

[RangerKarl](https://www.gog.com/forum/strike_commander/missile_gullibility/post1) asked the question in 2013. Strijkbout had trouble with the AIM-9J too. Shadow86 suggested slowing DOSBox down and argus11111 tried it in the campaign. SilentHunterUK raised the limitations of early missiles. [Dregosz](https://www.gog.com/forum/strike_commander/missile_gullibility/post7) compared his floppies with the CD and [Harr-Nuta](https://www.gog.com/forum/strike_commander/missile_gullibility/post10) showed in 2017 that you could change the way the CD game handled missiles.

We heard Billy through the controller grips for the first time thanks to **Pixel1011’s [SteamHapticsPlayer](https://github.com/Pixel1011/SteamHapticsPlayer) and [TritonLib](https://github.com/Pixel1011/TritonLib)**. [Pekka Leppaluoto’s recordings and track list](https://www.youtube.com/watch?v=1Rn_uXZdNOA) helped us identify the music. Thanks to the ScummVM team, the Munt developers and Nuke.YKT for the reference code and sound card emulation.

[Full credits and original posts](https://coderbananna.github.io/strike-commander-flight-deck/history.html#credits) · [How the grip radio works](docs/engine/grip-radio.md) · [Decoding the soundtrack](docs/engine/music.md)

## Rebuilding RealSpace

Open **NeoSC** on Windows to install a verified upstream package or locate your own. This experimental companion pairs the rebuild with your own CD data. It has its own controls, saves and settings. We’ve seen unexpected exits on **Continue mission**. Please [report issues to Flight Deck](https://github.com/CoderBananna/strike-commander-flight-deck/issues). [Compatibility notes](docs/engine/neosc-companion.md).


Flight Deck extends the original DOS engine. [Rémi Léonard](https://remileonard.github.io/) and his team are continuing [Fabien Sanglard’s work](https://github.com/fabiensanglard/libRealSpace) on **[libRealSpace](https://github.com/remileonard/libRealSpace)**, the independent open-source rebuild that powers NeoSC.

The rebuild is a work in progress. If you’ve flown that first mission over Mauritania as often as I have, [watch Rémi fly it in his new engine](https://www.youtube.com/watch?v=Hp_cA-aw7ng). I reckon you’ll see why I’m excited about where he’s taking it. [Follow his development updates on YouTube](https://www.youtube.com/@remileonard/videos).

## For engine developers

The [field notes](docs/engine/README.md) document the executable layout, saves, update clock, camera, drawing pages, textures and model records. The [scenery source](scenery/) includes the DOSBox observer, terrain and structure readers, renderer and input handling. [Build instructions](BUILDING.md) and [paired results](docs/engine/rendering.md) explain how to evaluate changes. Bring your own copy of the game. No original source code is claimed or required.

This is an unofficial fan project. Strike Commander and its marks belong to their respective owners. The ZIPs include the patch, launcher, original project artwork, documentation, and the modified SDL and DOSBox components with source and notices. They exclude the original game, the installed books, extracted textures and private profiles.
