# Strike Commander • Flight Deck

A community patch and launcher for the CD edition of *Strike Commander*. It adjusts missile behaviour and aircraft damage using the original F1.4 floppy game as a reference. You can also fly six campaign missions in practice mode without spending your pilot’s money or advancing the story.

**[Download for Windows](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v1.3.0/Flight-Deck-1.3.0-Windows.zip)** &nbsp; · &nbsp; **[Download for Steam Deck](https://github.com/CoderBananna/strike-commander-flight-deck/releases/download/v1.3.0/Flight-Deck-1.3.0-Steam-Deck.zip)** &nbsp; · &nbsp; [All releases](https://github.com/CoderBananna/strike-commander-flight-deck/releases)

**Use standard AI for normal play.** Both downloads include [Experimental manoeuvres](#experimental-manoeuvres), an optional test of how enemy pilots choose their next move. It’s off by default. Standard AI matched more of the floppy game’s missile outcomes in our opening escort tests.

Bring your own [Steam copy of Strike Commander](https://store.steampowered.com/app/3067110/). Run the original once and close it. Allow about 400 MB of free space. A matching CD installation can be selected manually. Other editions, including GOG, remain unverified. You don’t need floppy disks.

![Flight Deck launcher with Practice flights, Manual and changes, and printable controls](docs/launcher.png)

## Windows

1. Extract the Windows ZIP to a permanent folder outside the game installation.
2. Open **Flight Deck.exe**. It finds your Steam library. Use **Browse** for a manual installation.
3. Choose **Digital** for keyboard controls or **Analogue** for a proportional stick. Click **Launch game**. Both modes share your Flight Deck pilot and saves.

One Windows app handles both control modes and remembers your choice when opened directly. The launcher is unsigned and requires .NET Framework 4.8. No Python or administrator access is required.

### Add Flight Deck to Steam

Exit Steam fully, open **Flight Deck.exe** directly and click **Integrate with Steam**. Check the selected account, click **Apply integration** and restart Steam. The original game stays in your library.

| Steam shortcut | Flight controls | Steam Input template |
| --- | --- | --- |
| Strike Commander - Flight Deck | Digital | SC Flight 1.0 |
| Strike Commander - Flight Deck Analogue | Proportional stick | SC Flight Analogue |

Each preset opens the same app with its own Steam Input layout. To add a single shortcut, select a mode on the front page and untick **Add both Digital and Analogue presets**. Existing shortcuts are kept. Use Digital for the original two-grip Steam Controller.

If you switch modes inside the launcher, also switch the active template in Steam Input. The launcher preserves custom layouts. Selecting the matching shortcut is the easiest way to start in the right mode.

**Upgrading from 1.2?** Integration updates recognised shortcuts in place. Keep the old launchers if you might want to roll back. To undo the changes, exit Steam and select **Integrate with Steam → Remove integration** in the new app. Backups are under `%LOCALAPPDATA%\Strike Commander Missile Fix\Steam integration`.

## Steam Deck

1. In Desktop Mode, exit Steam fully. Extract the Steam Deck ZIP into Home. When upgrading, keep your existing `SC-Deck/profile` folder.
2. Open **SC-Deck** and run **Setup.sh**. If it opens in an editor, run `bash "$HOME/SC-Deck/Setup.sh"` in Konsole.
3. Choose automatic integration, then **Analogue** or **Digital**. Restart Steam and press **Play** on the existing **Strike Commander** entry. Move the stick past halfway, release it and press **A**.
4. To change modes or restore previous settings, exit Steam and run **Integrate.sh** again.

If you have custom launch options or prefer manual setup, see [the Deck instructions](SC-Deck/START%20HERE.txt). The installer preserves custom controller settings. Select **SC Flight Analogue** or **SC Flight 1.0** in Steam if needed.

The kit uses Python 3.8+, Proton and the DOSBox supplied with your game. Keep SC-Deck in place. The installer is version 1.3 and the DOS menu still displays 1.2. [Alternate shortcut and Windows preparation](SC-Deck/Read%20me.txt) are available. Tested with DOSBox, simulated input and mock Steam folders. Physical Steam Deck and SteamOS testing are still pending.

### Library artwork on both platforms

Windows uses available local Steam artwork for the shortcuts. The Deck keeps the original game artwork by default. To download [community artwork for Strike Commander](https://www.steamgriddb.com/game/5247485), enter a [personal SteamGridDB API key](https://www.steamgriddb.com/profile/preferences/api) during integration. The key is used for that session only. Custom artwork takes priority. On Windows, open the original game page in Steam to populate its cache, exit Steam and choose **Refresh integration** to fill missing images.

![Flight Deck on DOSBox showing the input check and main menu](docs/portable.png)

## What’s in the launcher?

| Feature | Windows | Steam Deck |
| --- | --- | --- |
| Campaign | Launch game | A |
| Six isolated practice missions | Practice flights | L3 |
| Controls and printing | View controls or Print | R2 |
| Manual, changes and results | Manual & changes | R5 or K |
| Final opponent’s loadout | CD or Floppy | X |

The loadout switch only changes the final duel. Both choices include missile, decoy, proximity, live clock and damage fixes. Use **Alt+O → Gameplay** for Enemy Intelligence.

The Windows manual opens offline in your browser. On Deck, use **X** to turn pages, **B** to return, or open **Manual.html** in Desktop Mode for the full guide. Printing uses the desktop browser. Direct DOSBox shortcuts can display the cards. Open **Controls.html** to print outside the game.

[Printable controller reference (PDF)](docs/Flight-Deck-Controls.pdf) | [Analogue card](docs/controls.png) | [Digital card](docs/controls-digital.png) | [Hold L5](docs/controls-l5.png)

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

- **Windows** — Open **Practice flights**, tick **Experimental manoeuvres** and select **1A**. The checkbox applies to the next launch.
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

[How we tested](results/README.md) · [Changelog](CHANGELOG.md) · [Build instructions](BUILDING.md)

## Saves and rollback

Flight Deck verifies the original files, prepares a separate copy and imports available saves once. **Later progress stays local to Flight Deck.** Back up the whole profile with the game closed.

- Windows uses **Open saves** or `%LOCALAPPDATA%\Strike Commander Missile Fix\Flight Deck 1`.
- The portable kit uses `SC-Deck/profile`. Preserve this folder when upgrading. Never upload a prepared profile.

To return to stock, use the original Steam entry and restore its previous launch options. If you encounter a problem, [open an issue](https://github.com/CoderBananna/strike-commander-flight-deck/issues/new) with your platform, build, mission, weapon and steps to reproduce it. Leave personal saves, account information and game files out of the report.

This is an unofficial fan project. Strike Commander and its marks belong to their respective owners. The downloads include the community launcher, project artwork, patch data and documentation. They exclude the original game, installed PDFs, DOSBox and player profiles.
