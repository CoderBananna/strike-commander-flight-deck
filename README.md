# Strike Commander • Flight Deck

A community patch and launcher for the CD edition of *Strike Commander*. It adjusts missile behaviour and aircraft damage using the original F1.4 floppy game as a reference. You can also jump into all 76 missions across the original campaign and Tactical Operations without spending your pilot’s money or advancing the story.

**[Download for Windows](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v1.6.2/Flight-Deck-1.6.2-Windows.zip)** &nbsp; · &nbsp; **[Download for Steam Deck](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v1.6.2/Flight-Deck-1.6.2-Steam-Deck.zip)** &nbsp; · &nbsp; [All releases](https://github.com/CoderBananna/strike-commander-flight-deck/releases)

**Use standard AI for normal play.** Both downloads include [Experimental manoeuvres](#experimental-manoeuvres), an optional test of how enemy pilots choose their next move. It’s off by default. Standard AI matched more of the floppy game’s missile outcomes in our opening escort tests.

Bring your own [Steam copy of Strike Commander](https://store.steampowered.com/app/3067110/). Run the original once and close it. Allow about 400 MB of free space. A matching CD installation can be selected manually. Other editions, including GOG, remain unverified. You don’t need floppy disks.

![Flight Deck launcher with Joystick steering assist, calibration, controls and guides](docs/launcher-analogue.png)

## Windows

1. Extract the Windows ZIP to a permanent folder outside the game installation.
2. Open **Flight Deck.exe**. It finds your Steam library. Use **Browse** for a manual installation.
3. Choose **Keyboard** for keyboard controls or **Joystick** for a proportional stick. Click **Launch game**. Both modes share your Flight Deck pilot and saves.

One Windows app handles both control modes and remembers your choice when opened directly. The launcher is unsigned and requires .NET Framework 4.8. No Python or administrator access is required.

### Add Flight Deck to Steam

Exit Steam fully, open **Flight Deck.exe** directly and click **Integrate with Steam**. Check the selected account, click **Apply integration** and restart Steam. The original game stays in your library.

| Steam shortcut | Flight controls | Steam Input template |
| --- | --- | --- |
| Strike Commander - Flight Deck (Keyboard) | Arrow keys | Controller to Keyboard |
| Strike Commander - Flight Deck (Joystick) | Proportional stick | Controller to Joystick |

Both entries use the same app. The original two-grip Steam Controller uses Keyboard. **Joystick** provides proportional steering with optional steering assist. Open **Calibrate stick** to measure your own centre, deadzone and travel or restore recommended defaults.

**Upgrading from 1.4.4 or 1.5.0?** Close the game and launcher and extract the complete ZIP over your existing launcher in the same folder. You can keep the existing Steam shortcuts.

**For earlier versions**, with Steam closed, extract the complete Windows release, open **Flight Deck.exe** directly and use **Integrate with Steam → Refresh integration**. Restart Steam. Keep the Steering folder beside the launcher. If you use your own bindings, untick **Use matching Steam Input profile** beneath **Launch game**. To undo managed changes, use **Remove integration** with Steam closed.

## Steam Deck

1. In Desktop Mode, exit Steam fully. Extract the Steam Deck ZIP into Home. When upgrading, keep your existing `SC-Deck/profile` folder.
2. Open **SC-Deck** and run **Setup.sh**. If it opens in an editor, run `bash "$HOME/SC-Deck/Setup.sh"` in Konsole.
3. Choose automatic integration, then **Joystick** or **Keyboard**. Restart Steam and press **Play** on the existing **Strike Commander** entry. Move the stick past halfway, release it and press **A**.
4. To change modes or restore previous settings, exit Steam and run **Integrate.sh** again.

If you have custom launch options or prefer manual setup, see [the Deck instructions](SC-Deck/START%20HERE.txt). The installer preserves custom controller settings. Select **Strike Commander - Controller to Joystick - Steam Deck** or **Controller to Keyboard** in Steam if needed.

The kit uses Python 3.8+, Proton and the DOSBox supplied with your game. Keep SC-Deck in place. The private DOSBox copy uses the same steering filter as Windows with fixed recommended calibration. In Joystick mode press **Y** before launch to choose Steady roll or Full roll. Both keep full pitch travel. [Alternate shortcut and Windows preparation](SC-Deck/Read%20me.txt) are available. Tested with DOSBox, simulated input and mock Steam folders. Physical Steam Deck and SteamOS testing are still pending.

### Library artwork on both platforms

Windows uses available local Steam artwork for the shortcuts. The Deck keeps the original game artwork by default. To download [community artwork for Strike Commander](https://www.steamgriddb.com/game/5247485), enter a [personal SteamGridDB API key](https://www.steamgriddb.com/profile/preferences/api) during integration. The key is used for that session only. Custom artwork takes priority. On Windows, open the original game page in Steam to populate its cache, exit Steam and choose **Refresh integration** to fill missing images.

![Flight Deck on DOSBox showing the input check and main menu](docs/portable.png)

## What’s in the launcher?

| Feature | Windows | Steam Deck |
| --- | --- | --- |
| Campaign | Launch game | A |
| All 76 missions | Jump to Mission | L3 |
| Full briefings and maps | In the mission browser | Briefings.sh in Desktop Mode |
| New or copied campaign save | Save Game Generator | Save Game Generator.sh in Desktop Mode |
| Controls and printing | View controls or Print | R2 |
| Manual, changes and results | Manual & changes | R5 or K |
| Final opponent’s loadout | CD or Floppy | X |

The loadout switch only changes the final duel. Both choices include missile, decoy, proximity, live clock and damage fixes. Use **Alt+O → Gameplay** for Enemy Intelligence.

The Windows manual opens offline in your browser. On Deck, use **X** to turn pages, **B** to return, or open **Manual.html** in Desktop Mode for the full guide. Printing uses the desktop browser. Direct DOSBox shortcuts can display the cards. Open **Controls.html** to print outside the game.

## Jump to Mission

Pick any of the **46 Strike Commander** flights or **30 Tactical Operations** flights, including alternate branches. Search by code, location, aircraft or objective on Windows. On Deck, press **L3**, cycle with **X**, press **A** to select and **A** again to fly. These are standalone cockpit starts with preset stores. The campaign option still uses your real saves.

The briefing shows your aircraft, loadout, tactical advice, known payment and scripted contacts. Counts include friendly aircraft and later waves. Windows reads 45 zoomable maps from the matching Steam Playtesters’ Guide in your game’s Extras folder. Mission 12B and the expansion use navigation plots from the game. The launcher works without the PDF. On Deck, run **Briefings.sh** in Desktop Mode to open the searchable companion and use its mission codes in the DOS menu.

![Tactical Operations mission browser with navigation points and briefing](docs/missions.png)

## Save Game Generator

Choose **Strike Commander** (.SAV) or **Tactical Operations** (.TO1). On Windows open **Save Game Generator**. On Deck run **Save Game Generator.sh** in Desktop Mode after setup.

1. Start a pilot or copy a compatible save. Name it and choose a callsign.
2. Enter cash in dollars, from $0 to $999,999,000 in steps of $1,000. Set the nine weapon counts as needed.
3. To change just your funds or supplies, choose **Keep saved progress and story choices**. Picking a mission creates a fresh checkpoint with the pilot details, money and stores you entered. Previous outcomes, roster changes and story flags are reset.
4. Choose **Create new save**. Open the matching campaign and use **Load Game** with the short DOS filename shown. Your original stays intact. Keep the .fdname file with the save to retain its full label.

There are **45 main campaign checkpoints and 30 Tactical Operations checkpoints**. 14B starts automatically after a successful 14A. For 14B alone, use Jump to Mission. On 5A select the truck to leave for the strike base. Some briefings ask you to select a wingman.

![Tactical Operations save generator with campaign cash, mission and inventory controls](docs/generator-to.png)

## Controller diagrams

[Print the four-page PDF](docs/Flight-Deck-Controls.pdf) · [Steam Controller](docs/triton.svg) · [Steam Deck](docs/neptune.svg) · [Xbox](docs/xboxone.svg) · [Original Steam Controller](docs/steamcontroller_gordon.svg)

Windows **View controls** and **Print** open the diagram for the detected controller. On Deck run **Controls.sh** in Desktop Mode. If detection picks the wrong device, choose it in **Controls.html**. Select **Flight** or **Hold** for the individual commands and keyboard equivalents. On Steam hardware touch either pad, slide and click. With a right stick, press it to return to the forward view. Hold L5 for the second set of controls on Deck and the four-grip controller.

### Check for updates

On Windows, select **Check for updates** beside Flight Library. On Steam Deck, press **R1 / RB** (keyboard **U**) on the home screen when launching through the Steam integration. Press **B** to return to your selected mission. If you launch DOSBox directly, use **Check for updates.sh** in Desktop Mode. Steam can stay open for a check.

Only a manual check contacts GitHub for the latest stable release. You can compare versions without downloading or installing anything. [Browse releases](https://github.com/CoderBananna/strike-commander-flight-deck/releases) to update when you choose.

### Controller shortcuts

Release L5 or View (Back on Xbox 360) and tap **B for Escape**. **A** sends Enter. These work with all nine supplied Steam Input layouts, including Keyboard on the original two-grip Steam Controller.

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

To return to stock, use the original Steam entry and restore its previous launch options. If you encounter a problem, [open an issue](https://github.com/CoderBananna/strike-commander-flight-deck/issues/new) with your platform, build, mission, weapon and steps to reproduce it. Leave personal saves, account information and game files out of the report.

This is an unofficial fan project. Strike Commander and its marks belong to their respective owners. The downloads include the launcher, project artwork, patch data, documentation and a modified SDL 1.2 library with source and licence in Steering. They exclude the original game, installed PDFs, DOSBox and player profiles.
