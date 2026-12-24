# Asset Studio

[Using Asset Studio](../../studio/Guide.txt) · [Building a new mission](mission-scripting.md) · [Example project](../../studio/Ridge%20Patrol.json) · [Round-trip checks](../../tests/studio.mjs)

Flight Deck reads a verified Strike Commander CD installation. On Windows choose **Asset Studio** on the home screen. The local launcher serves the interface from its own resources. In Desktop Mode on Steam Deck, **Asset Studio.sh** serves the same interface from the package and reads a prepared profile. Both use a random port on the loopback interface and an unguessable session path. The Windows process owns the session. The portable helper stops after an hour without requests.

## What comes from the game

The original disc may store 2,048 bytes per sector or 2,352 with data at byte 16. Both readers present logical 2,048-byte sectors. The browser only gets blocks of the disc, LILTRE.TRE, the Flight Deck mission catalogue, reference numbers and interface files. Projects stay in the tab until the user saves JSON.

* **Objects.** BIGTRE.TRE begins at logical byte 5,488,640. TOBIGTRE.TRE begins at 47,003,648. A four-byte little-endian count precedes entries starting at byte 8, with a stride of 74. We use the path at +1, relative offset at +66 and size at +70. The object viewer decodes local IFF meshes, texture maps, detail levels, sprites and data records. The camera, shading and filtering in the inspector are independent of the DOS rasteriser and of the live scenery frontend.
* **Reference.** The 63 guide lookups in [stats.json](../../studio/stats.json) cite printed pages 84–92 of Origin’s Playtesters’ Guide. The gallery keeps combat figures separate from raw object fields. A guide number can describe a class or a role. It need not match every variant. One example is the pair of friendly and hostile F-16 kill numbers on page 89.
* **[Cinema](cinema.md).** The local preview runs 16 scenes through the CD game in a temporary directory with a choice of three sound cards. The layer inspector still offers the earlier silent montages.
* **[Music](music.md).** Compare individual cues and save a personal WAV or MP3 from your own game files.
* **Terrain.** The world is an 18 × 18 array of tiles. Its three resolutions store 20 × 20, 10 × 10 and 5 × 5 vertices per tile. Six bytes describe a vertex. A height edit changes the signed little-endian elevation, updates aligned samples at the coarser levels, and refreshes the maximum for the affected tile. The exporter preserves the directory tags and untouched members. Existing runway geometry and placed buildings remain fixed, so the brush protects their surroundings by default.

## Editing missions without rewriting their scripts

A map project uses format `flight-deck-map`, version 1. A `flight-deck-sortie` version 1 project wraps a map and supplies a custom display title, changed actor rows and the player’s weapon groups. IDs are zero-based indices into the selected CD template. Coordinates are the signed game values. The authoring grid and the engine’s 3D axes can use different names and signs. Check the conversion before importing a project into another renderer.

The original MISN form has big-endian IFF lengths and little-endian payloads. AREA records have 49, 53 or 65 bytes for spheres, cylinders or boxes. Their signed 24.8 X and Y values start at +33 and +37. PART records are 62 bytes. The CAST index is at +0, the model at +2, the area index at +26 and relative placement flag at +28. The signed 24.8 coordinates begin at +29, +33 and +37. The editor preserves fractional bytes. Heading and speed occupy 16-bit words at +41 and +43. Cast IDs, dialogue, teams, triggers, program bytes and hook indices are preserved. Moving a referenced area can still change when a trigger fires.

The player inventory is a separate OP2MISN.IFF. Only WPNS records inside the player’s weapon group are changed. Each has a two-byte count and an eight-byte name. The initial campaign inventory and script structure stay intact. The preview limits group sizes and preserves the gun slot. These bounds are editing safeguards, not a claim about every real aircraft’s hardpoints. Projects do not add campaign slots. The custom name and flight-plan notes remain in JSON.

## Windows test flights

The browser requests a template edit or submits a new mission design. The launcher validates the design and generates its scripts independently. It cannot pick a file path or send an executable. Flight Deck asks for native confirmation. It prepares an independent Studio profile without importing campaign saves and uses a separate control backup. The selected difficulty image is copied and the selected mission alone is edited. DOSBox mounts that private CUSTOM.ISO. Inventory and the selected terrain pack go in its DRILL12 directory.

The existing enhanced renderer reads terrain by fixed disc extent. A recompressed pack can be a different size. For an edited map the launcher creates a separate Observer directory with a fixed-length projection for the host containing the terrain header, high-detail grid and original structures. The observer reads structure models from the original BIGTRE section. This projection is private to the renderer. The game reads the complete variable-length, three-level PAK. The browser exports the complete file. In the Ridge Patrol run we compared all 129,600 high-detail vertices between those two representations. They matched, with three heights changed from stock.

## Interoperability and checks

Rémi Léonard’s [mission notes](https://remileonard.github.io/librealspace/2025/03/16/strike-commander-remake-missions-copy.html) and [libRealSpace mission reader](https://github.com/remileonard/libRealSpace/blob/e16a0c49efed921dc5d89bd2e0d31bac0bb6692d/src/realspace/RSMission.cpp) informed the comparisons. For interchange experiments, use the individual native files locally. The JSON project format requires Flight Deck or a future adapter.

* All 76 unedited missions and inventories exported byte-for-byte unchanged. The corpus contains 1,971 actors and 366 mission areas.
* Rémi’s [terrain reader](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/tools/terrain_map.py) read edits across all 17,496 tile records at all three levels. His [mission tool](https://github.com/remileonard/strike_commander_re/blob/2e10185c5b2a62c7e5ed7d8cad83c8251e44a9d7/tools/mission_prog.py) found 2,460 unchanged script links. The [older Python reader](https://github.com/remileonard/libRealSpace/blob/e16a0c49efed921dc5d89bd2e0d31bac0bb6692d/scripts/parse_mission.py) read every actor but misread cylindrical areas in 12B, D1, DW and D2 on both original and edited inputs. A full playthrough in libRealSpace remains untested.
* The headless Flight Deck runtime entered edited 1A, 12B, 15A, A1 and D1 scenarios. Across 1,120 emulator steps each, the enhanced frontend accepted 107, 77, 126, 103 and 95 flight views respectively. These short runs establish startup and rendering. They do not establish that every custom objective is winnable.
* Browser tests checked both local bridges, project import/export, tab changes, model links and compact layouts. The portable helper ran against a prepared CD image on Windows. No physical Steam Deck was used.

To repeat the read-only format checks with Node 24, run `node tests/studio.mjs "/path/to/SC.dat"`. Use the verified raw disc or a matching cooked ISO. The test works in memory. For a Windows build with a prepared engine kit, run `Build.ps1`, then `Build.ps1 -TestIntegration` and `python -I tools/package.py`. See [the build notes](../../BUILDING.md) for the engine and steering dependencies.
