# Optional FFmpeg downloads

Studio looks for the actual encoders when you open Music or Cinema. MP3 needs `libmp3lame`. MP4 needs `libx264` and `aac`. If one format already works, you can keep using it while you decide whether to add the other one. Playback and WAV export work without FFmpeg.

Setup and Studio share the same helper on each platform. We use two of the providers listed on the [FFmpeg download page](https://ffmpeg.org/download.html). These are third-party builds. The download only starts when you ask for it.

| Platform | Package | Archive SHA-256 |
| --- | --- | --- |
| Windows x64 | [Gyan 9.1 essentials](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) | `b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd` |
| SteamOS and Linux x86-64 | [FFmpeg-Builds 9.1 static GPL](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-11-30-12-45) | `1baa4ab43583a6c9882e7c7e61ed3bf16f8f09254c9a4265d616c30fe1fdf173` |

The helper checks the size and digest, extracts only the executable and licence into a temporary folder, verifies both files, then asks FFmpeg for its encoder list. Only then does it rename the folder to `Media tools` beside the launcher. It leaves other FFmpeg installations alone. The source, build options and licences are available from the linked providers.

Studio sends an empty same-origin POST to its local session. The browser supplies no executable path, download URL or command line. The game runs offline and the export uses local files. A failed or retired download leaves playback available. You can also install a compatible build on your PATH and restart Flight Deck.

## Checking a future build

- Check the pinned URLs, archive sizes, internal names and hashes in [ExportTools.cs](../../windows/ExportTools.cs) and [exports.py](../../SC-Deck/exports.py). Update the download sizes in the installer and Studio if needed.
- Run `python tests/media_exports.py` on Linux. Add the verified tar.xz path as the last argument to exercise extraction and encode silence and a black frame.
- Run `python tools/package.py` on Windows after building the launcher. The wizard tests cover failure, installation, backups and removal. Check the portable player with FFmpeg absent from PATH, including a retry after a failed download.
