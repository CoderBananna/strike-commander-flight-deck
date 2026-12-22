# Original terrain textures and static structures

[Engine index](README.md) · [Camera and page handling](foreground.md) · [Terrain experiments](testing.md) · [R3 shot observations](terrain-r3.csv)

The Windows R3 experiment keeps the CD simulator at grid width 15 and reads its completed drawing passes. The earlier R2 change overlapped the distant terrain with the nearby scene to close the strip of exposed background. R3 keeps that overlap, uses original map materials and corrects the diagonal of each terrain square. All game data come from a local installation. No game assets accompany these notes.

## Decode a terrain cell

Follow the [map and camera notes](graphics.md) for the reference layout. Read offsets in a PAK directory as little-endian dwords masked to 24 bits. Entry zero of the directory gives the end offset, then the starts of individual members follow. Repeated offsets can encode empty members. Check bounds before slicing. In the measured map packs, member zero contains the IFF description, members 1–3 the three terrain levels and member 5 the object tiles.

The finest grid is 18 × 18 tiles, each holding 20 × 20 six-byte records. Within a tile the column advances first. The medium and low levels have 10 × 10 and 5 × 5 points per tile. For a first-level record in the tested packs we used the following interpretation.

| Byte | Interpretation |
|---|---|
| +0 | Signed little-endian 16-bit elevation. Alaska has below-zero samples |
| +2 | Shade in the range 0–255 |
| +3 | Material class |
| +4 | Texture ID for triangle A, B, D |
| +5 | Texture ID for triangle A, D, C |

A is the current point, B the next column, C the next row and D the next column of the next row. Increasing the row decreases world Y. The shared diagonal is A to D. Among the fully matched projected commands in our capture sample, all 44 textured A/B/D triangles and 51 textured A/D/C triangles using handler 0x195C had a nonempty ID in the corresponding slot at A. The match used a squared vertex error threshold of 4.5 original screen pixels squared. The old B/C diagonal produced discontinuities.

An ID of 255 in a terrain record selects untextured shading. The reference material ramps used by the experiment start at palette indices 160, 32, 96, 64, 128, 0 and 184 for classes 0–6. The shade spans are 7, 23, 23, 23, 23, 23 and 15. The rock and snow assignments are provisional. Verify the actual video palette in each view. A fixed RGB table loses lighting changes.

## Find the textures

In the tested CD profile the directory of LILTRE.TRE contains 27 records, 74 bytes each, starting at byte 8. In a record, the path starts at +1. The little-endian dwords at +66 and +70 give file offset and size. Locate TXM/TXMPACK.PAK by name. Its directory has 255 images. Each image begins with two little-endian words giving width and height followed by one palette index per texel. There were 227 images at 64 × 64, 14 at 124 × 124, 3 at 125 × 125 and 11 at 128 × 128.

The terrain description contains TXMS / MAPS. The observed 12-byte entries give a little-endian base ID, eight name bytes, a flag byte and a count. In Mauritania the earth/desert transition starts at 66, 138 and 210 for the three levels. Each group has six entries. Across Mauritania, Canyon, Alaska and Arena we found 79,269 nonempty ID assignments across all three levels. Every ID fell in a declared range. The count includes repeated references.

R3 uses the finest grid throughout the 41-cell search. It projects the triangle coordinates and interpolates UVs using reciprocal camera depth. A/B/D use (0,0), (1,0), (1,1). A/D/C use (0,0), (1,1), (0,1). A small four-tap filter reduces shimmer. The experimental sampler falls back to interpolated shading for high guide or unused texture indices (224 and above). That threshold, lighting and filtering are host choices. A texture ID on a map record and a colour index inside a texture are different things.

The outer horizontal and forward-depth limits are about 41,600 world units. The distance fade ends near the outer limit. The native cockpit, foreground surfaces and effects remain protected by the earlier mask. This can still leave a visible change of lighting or detail near a boundary.

## Follow a building

The object member is itself a tiled PAK. A nonempty tile in these packs contains a little-endian count followed by 70-byte records. The initial name identifies the intact object. Three signed dwords at +22 are the world position in 1/256 units. A 3 × 3 matrix of signed dwords starts at +34. For world component i, add the dot product of local vertex coordinates with column i of the matrix, divided by 256, to the position. Then convert to world units. Check this against the rotated hangar in Mauritania.

For the verified base CD layout the larger TRE directory was at disc byte 0x53C000 with 545 entries and offsets relative to that archive. Resolve OBJECTS/<name>.IFF locally. Walk the nested FORM chunks, reading big-endian IFF lengths and skipping padding after odd lengths. The following chunk payloads worked for selected static structures.

| Chunk | Observed contents |
|---|---|
| VERT | Three little-endian signed dwords per vertex |
| VTRI | Eight-byte faces. Bytes 1, 2 and 3 are vertex indices |
| TXMP | Eight name bytes, width and height words, LZ marker and compressed indexed data. Expected output length is width × height |
| UVXY | Eight bytes per textured face. Face index, texture index and three U/V byte pairs |

For nearby buildings the frontend requires at least two matching projected faces from the game, cyclic vertex order and a small reprojection error. It uses the submitted positions and the visible owner mask. Clipped or unrecognised faces keep their native treatment. The optional distant pass starts beyond 9,000 horizontal units. It projects selected static models into eligible background only, tests terrain along the sight line and uses a depth buffer between structures. It excludes mobile objects, anti-aircraft weapons and ships. Static placement data cannot establish whether the game has destroyed a structure, so this option starts disabled. It is a visual preview.

## Verification

The 147 paired shots used the R3 terrain DLL and the same observer and command sequences as the [foreground study](foreground.md). Join the CSV by suite, difficulty and shot. All recorded reference fields, excluding elapsed host time, matched for 147 cases. The builds credited 84 kills apiece. Across 190,039 complete scenes, 49,553,678 texture-assigned output writes occurred at a forward depth of 30,000 units or more. The counters include writes subsequently covered by a nearer surface. They do not count unique pixels or final visible textures.

The building pass runs afterward in the Windows frontend and was tested separately. The 100-scene replay included 85 reference frames and 15 from a banked controller flight. Every changed sample stayed inside classified geometry or eligible background. The old exposed strip remained covered in the controller captures and the external test frame. The extracted Windows package reproduced 26 shared RGB captures exactly. In two automatic-camera trials, toggling distant buildings preserved all 725 scene records including 380 external ones, excluding host render time. This checks the recorded camera and simulation metadata. It does not establish sustained real-time performance or prove correct placement for every mission.
