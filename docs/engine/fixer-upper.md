# The Fixer Upper

## What changed in 2.1.3

Chaff and flares came through on the LCD Deck. For some of the other effects I had to turn the volume down and put my ear up to the thing. We ran the eight trackpad effects separately. The five I could feel lasted 120 to 216 ms. The three faint ones lasted 70 to 83 ms at +2 dB.

We kept the pulse timing within each cycle and increased the repeat count and gain. The cannon now gets 128 ms, lift-off 133 ms and gear up 144 ms, all at +3 dB. We haven’t yet measured how much difference that makes in flight.

**Auto** is the default for new Steam Deck profiles. It checks for a Deck and looks for another visible controller before sending anything directly. It also needs a live report from the built-in pads. If the check fails, ordinary controller rumble stays available. Steam can hide the identity of an attached device. Choose **Strong** or **Standard** to use ordinary rumble only. **Deck pads** explicitly adds the built-in effects. To change your saved setting, select **Rumble strength**, press **A** to cycle through the choices and start a flight.

[Valve puts one linear resonant actuator under each trackpad](https://www.steamdeck.com/en/faq). Rest a thumb on each pad, then try the same pulse holding the Deck as you usually would. If the result changes, tell us. The two tests below take different paths to the hardware.

## Try a controller or flight stick

On Windows, open **Settings → Rumble Lab** in Flight Deck. If you use a Steam Input layout, open Flight Deck through Steam. A portable copy can also run `"Flight Deck.exe" --rumble-lab` from its own folder.

On Steam Deck or Linux, run the [installer](https://coderbananna.github.io/strike-commander-flight-deck/#download) in Desktop Mode. If you already have Flight Deck, select **Rumble Lab and diagnostic reports**. Choose **Download and try Rumble Lab**. You can open it again from the **Flight Deck - Rumble Lab 2.1.4** desktop shortcut. On a Deck, select **Other controllers** to test an external pad.

1. Plug in your controller. With one device the lab selects it for you. With several, pick one from the list. Press **Rescan** if you reconnect it.
2. Move a stick and press a button. On Linux, choose **Check buttons & axes** first. The display shows what the driver sends. A D-pad may appear as buttons or a hat. The numbers are the driver’s control numbers and can differ between Windows and Linux.
3. Choose **Low channel**, **High channel** or **Both channels** and press **Test pulse**. Try a landing or a missile hit for comparison. Under **Tune your own**, adjust the two motor levels and the duration. Some controllers combine the two channels.
4. Rate the pulse, choose **Keep as favourite** and compare it with the next one. **Report & QR** includes the last 12 attempts and your favourite. Press **Read report** to check what you’re sharing. Your controller’s display name and live inputs stay out of it.

If the pad only provides input, you can still check the axes, buttons and hat. Rumble depends on the driver, how you connected the controller and which device Steam presents to the game. A stick with force feedback may support spring or resistance effects alone. This lab only tests rumble. The Steam Controller’s radio audio is separate.

## Give the Deck’s own trackpads a crack

In Desktop Mode, use the installer above and open **Deck trackpads**. Leave Steam open. The lab opens in your browser and you can run it again from the desktop. Finish any games first so you can tell which app sent the pulse.

1. Start with **Deck trackpads**. Try **Left**, then **Right**, then **Both**. Rate each pulse. If one side feels different, leave the sliders alone for that comparison.
2. Pick **In game · landing** as a reference. Go back to **Tune your own** and try 160, 200 and 250 Hz at the same gain and duration. See which one you can feel most clearly. Try a little more gain or a longer pulse if you need it.
3. Choose **Keep as favourite**. You can replay it between tests. Try **Other controllers** for chaff and flare if Linux lists a compatible device. The Steam virtual pad can appear alongside a physical controller. Check which one you’ve selected.
4. Tell us where you had your hands and whether game rumble was on in Steam. Choose **Read report** or **Report & QR**. Copy the text or photograph every numbered square, including the white border. If you’re comparing two ways of holding the Deck, make a report for each.
5. Choose **Finish**. The favourite lasts for this session and appears in the report. Your aircraft and in-game feedback settings stay as you left them.

Use the same installer command to remove the lab. It checks the files before removing its own folder and desktop shortcut. It leaves your reports in place. Running the lab leaves your game installation alone.

## What each route tests

* **Windows** uses the game’s bundled SDL 3 library. The lab opens one joystick at a time, checks its [capabilities](https://wiki.libsdl.org/SDL3/SDL_GetJoystickProperties) and asks for a [timed rumble](https://wiki.libsdl.org/SDL3/SDL_RumbleJoystick) only when available. The game presets use the standard intensities and durations from [the shared table](../../support/pulses.csv). The lab sends a stop when focus changes, the controller changes or the window closes.

* **Deck trackpads** uses the short pulse report in the [Linux Steam driver](https://github.com/torvalds/linux/blob/master/drivers/hid/hid-steam.c#L698-L740). We check the USB ID 28de:1205, verify the opened node and wait for a live Deck input report. The [SDL Deck implementation](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_steamdeck.c) documents the input format. We keep no input values. Report 0x8f swaps the side numbers. The wire value for left is 1 and right is 0. Each burst specifies on time and gap in microseconds, a finite count and gain in dB. Our sliders limit gain to −12 through +6 and bursts to 320 ms. Frequency here means pulse repetition rate. We haven’t measured the physical vibration frequency. The eight Deck presets come from [deck_pads.py](../../SC-Deck/deck_pads.py).
* **Other controllers** asks Linux for a controller advertising FF_RUMBLE, checks the chosen device again and uploads one [finite force feedback effect](https://docs.kernel.org/input/ff.html). Strong and weak are channels. They don’t necessarily correspond to your left and right hands. The flare and chaff values come from [countermeasures.h](../../scenery/countermeasures.h). The actual game goes through SDL and Proton. [Steam Input](https://partner.steamgames.com/doc/api/isteaminput) can translate those calls and apply user settings. Desktop Mode may expose no force feedback device. The pad test works independently when Linux grants access.
* **Sent** means the OS accepted the request. Ratings tell us what you actually felt. A USB receiver alone tells us little about the attached controller. Gamepad counts can include virtual devices. A permissions error is useful information too. Please leave system permissions alone.

## Reports and privacy

Flight Deck saves the latest report per category as text and a self-contained HTML viewer. On Linux look in ~/.local/state/strike-commander-flight-deck. On Windows open %LOCALAPPDATA%\Strike Commander - Flight Deck\Fixer reports. Windows Setup has a **Report & QR** button. In Flight Deck go to **Settings → Report & QR**. On Linux run the installer, select **Rumble Lab and diagnostic reports** if you already have Flight Deck, then choose **Read system report**. The installer also offers a report on setup errors. An error before the script downloads or before Python starts can’t launch the viewer.

Reports contain a UTC timestamp, version, stage, selected failure codes, platform information, Steam detection, storage range, visible controller interfaces and capabilities. The Windows launcher adds the route, calibration summary and feedback preferences when available. Linux reports can include the number of detected Steam libraries, Proton installs and templates. FF means force feedback, RW means read/write access, XY means two stick axes and hat means a directional control. A 1 means yes. The lab includes your favourite and up to 12 recent attempts.

Review the text before sharing. No terminal transcript, account IDs, personal paths, USB serials, raw stick motion, ROMs or pilot saves go into the QR. The QR generator runs locally using [Kazuhiko Arase’s qrcode-generator 1.4.4](https://github.com/kazuhikoarase/qrcode-generator) under its [MIT licence](../../support/vendor/LICENSE.txt). The browser lab listens only on this computer with a random session address. It stops on Finish or after 20 minutes idle. The GitHub button opens [a new public issue](https://github.com/CoderBananna/strike-commander-flight-deck/issues/new). You decide what to attach and submit.

## Sending a long report

If your report fits in one QR code, your phone can read it as plain text. When compression saves you a photo, Flight Deck does it automatically. A phone scanner may show a string starting with **FDZ1**. Just send the photo. If you’d rather read it on the phone, choose **Show plain QR codes**. **Read report** and **Copy report** always give you the original text.

For several squares, include every numbered photo. If a code is missing we can tell you which one to send again. Older browsers without compression support show the plain codes.

To read photos locally, install Pillow and zxing-cpp, then run `python tools/read_report.py first.jpg second.jpg`. You can give it the photos in any order, including the ones from Trial 1. Keep each report’s photos together. Only the compressed codes have a checksum to tell us if you’ve mixed up two sets.

If you’ve already scanned the codes, save each plain scan in its own .txt file. For **FDZ1** codes you can put all the scans in one file, one per line. Keep the spaces inside each code. Pass the files to the same command using just Python.

The [viewer](../../support/qr-report.js) compresses the whole report with zlib, then uses Base45 in QR alphanumeric mode. Each part carries a version, the report’s Adler-32 checksum and its position in the set. The [reader](../../tools/read_report.py) checks for missing, conflicting or damaged parts and limits the expanded report to 64 KiB. Everything runs locally.

## Reproducing the tests

Run `python tools/fixer.py` to build the standalone Linux script and optional ZIP. The script embeds a SHA-256 check for the exact ZIP and each member. Only the report HTML is compressed inside the script. The [diagnostics](../../support/diagnostics.py), [menu](../../support/menu.py), [lab](../../support/lab.py) and [builder](../../tools/fixer.py) are here for inspection. Run `python tests/fixer.py` on x86-64 Linux with a C compiler to check the pulse layout, removal safeguards and installer error handling. For Windows use Build.ps1 with the normal Flight Deck runtime dependencies, then `py -3 tools/package.py`. The wizard tests run against a disposable folder. Run `./Build.ps1 -TestRumble` for the two virtual SDL controllers. This tests controller selection, one-channel output, stopping, replay, disconnects and an input-only stick without needing physical pads.
