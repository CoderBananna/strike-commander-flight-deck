# Maintaining the Flight Deck website

The [public site](https://coderbananna.github.io/strike-commander-flight-deck/) rebuilds after each push to main. The Pages workflow checks the links and shared content before deploying. A failed check leaves the last good site online.

## Edit once

- Edit `SC-Deck/Manual.html` for the pilot’s manual and installation steps. The website uses its articles directly. Keep the Windows and Steam Deck sections in the opening two columns. Give each new article a unique ID.
- Edit `SC-Deck/History.html` for the story, research and project timeline. Its article IDs also serve as chapter links. The campaign report comes from `SC-Deck/Campaign comparison.html`.
- Edit `site/hidden-history.html` for the separate feature about Origin’s game files. The homepage links to it just below the hero. Its map uses the 13 paired coordinates in `docs/engine/history/observations.csv`. To check the spreadsheet against the same editions, see `docs/engine/history/check_history.py`. The website build needs only the spreadsheet. Keep disc images and extracted game files out of the repository.
- The interactive viewer uses `SC-Deck/Controls.html`. Update the printable `docs/Flight-Deck-Controls.pdf` alongside any binding changes.
- The index takes public briefing fields from `SC-Deck/Missions.json`. Only those fields are included. The game, save data, mission stores and manual scans stay out of the site.
- The website’s Changelog links go straight to `history.html#history`. Edit the timeline in `SC-Deck/History.html` and keep `site/changelog.html` as a redirect for old bookmarks. The repository keeps detailed release notes in `CHANGELOG.md` and technical notes in `docs/engine/`.
- The Windows build embeds the guides. Rebuild it after editing and package both platforms from that same checkout. Installed copies keep their own documentation until upgraded.
- Set the release versions in `tools/package.py` when cutting both packages. The site checks the portable and Windows versions against the manual. Its download picker asks GitHub for the latest complete release when opened. The packaged version supplies the fallback links.

## Preview from the repository root

Use Python 3.13 and an empty output directory. The site does not need Node or an application server.

```sh
python -m pip install -r site/requirements.txt
python tools/build_site.py --out _site
python tests/site.py _site
python -m http.server --bind 127.0.0.1 --directory _site 8080
```

Open [the local preview](http://127.0.0.1:8080/). Check the four scenery comparisons, video, controller viewer, mission search, results filters and both download links. GitHub Pages uses GitHub Actions as its source. To redeploy the current main branch, run **Flight Deck website** in Actions.

Barlow, Barlow Condensed and IBM Plex Mono are served locally. Font licences accompany the WOFF2 files in `docs/assets/fonts`.
