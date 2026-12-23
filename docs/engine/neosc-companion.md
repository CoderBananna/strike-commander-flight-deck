# NeoSC in Flight Deck

Flight Deck helps people enjoy Strike Commander on modern computers. **Launch game** runs the original engine with Flight Deck’s fixes. **NeoSC** offers a second route into the game through Rémi Léonard’s independent [libRealSpace project](https://github.com/remileonard/libRealSpace), a rebuild of Origin’s RealSpace engine.

## Play on Windows

1. Select a Steam or GOG installation in Flight Deck’s Settings. The installer needs the original CD data from a copy you own.
2. Open **NeoSC** on the home screen. Choose **Install latest** and select a drive and parent folder, or **Locate** an existing trusted NeoSC folder. If the disc image is missing, Locate will add a private copy. Existing images are checked and left in place.
3. Choose **NeoSC**, **Enhanced** or **R4nkine**. Choose **Play**.
4. Use **Check for updates** on this page to check Rémi’s stable release. A new version goes into a separate folder with its own preferences and saves. Use **Locate** to return to an older one. The launcher has a separate update check for Flight Deck itself.

The launcher pairs the installation with SC.DAT. No game data or third-party engine is bundled. The original campaigns, Operation Southwind, repair system, custom missions, original-game patches and saves remain separate.

## Controllers

The single Flight Deck shortcut passes along its active Steam layout. NeoSC has its own input handling. Some functions differ from the original game. Set a personal layout if needed. The dedicated NeoSC shortcut belonged to a development preview and is retired by Refresh integration.

We observed unexpected exits after choosing Continue mission in a local Windows session. The cause is unresolved. Please include the selected build, version and last menu action in [Flight Deck issue reports](https://github.com/CoderBananna/strike-commander-flight-deck/issues).

## Compatibility notes

The tested [0.8.1 Windows release](https://github.com/remileonard/libRealSpace/releases/tag/december_081_fixes) reads its [configuration and raw CD image](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/executables/sc/main.cpp) relative to its working directory. When a fresh archive includes config.ini only at the top level, Flight Deck creates assets/config.ini from it and uses AdLib in place of the preset requiring external MT-32 ROMs. It leaves existing configs alone. The [engine’s own input definitions](https://github.com/remileonard/libRealSpace/blob/december_081_fixes/src/engine/GameEngine.cpp) describe the expected controls.

The latest stable asset is selected by Windows platform and filename. The downloader checks its size and GitHub SHA-256 digest, stages the ZIP, validates the layout and executable names, verifies the disc and remembers the selected program fingerprint. Unrecognised packages require review. A manual build of unknown provenance is labelled Local copy. No installation runs on startup.

The installer is a Windows preview. The Linux and SteamOS launcher has no automatic NeoSC installation. Proton, full campaign compatibility and cross-engine save conversion remain unverified.
