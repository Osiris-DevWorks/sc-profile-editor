# Test Plan

The living tester checklist for the release in progress. Amr runs it on the `build-installer` preview build of the release PR (`release/X.Y.Z` → `main`) before it merges.

- Each feature pushed to the active `release/X.Y.Z` adds its own section under that release's heading, titled `### #issue: short name`, with concrete items a tester can mark pass or fail.
- `/pre_release` copies the release's sections into the release PR body.
- After the release ships, `/ship_release` clears the sections so the next release starts empty.

## Next release

### #46: Export All Devices

- [ ] Load your live profile. On Device View, **Export All Devices…** is enabled; with no profile loaded it is disabled.
- [ ] Click it. The Save dialog suggests `SC_Devices_<today>.pdf` in your SC profiles folder. Save it.
- [ ] The success message gives the page count and lists any profile devices with no template (on your setup: VKB T-Rudder).
- [ ] Open the PDF on the PC: one page per device (FSM-GA, Gladiator L, Gladiator R, SEM standalone), in js order, each with a dark title strip like `VKB FSM-GA · js2`, and each page shows that device's own labels (not another device's).
- [ ] The PDF's bookmarks list every device; clicking one jumps to its page. Arrow keys / Page Down move one device at a time.
- [ ] Copy the PDF to a tablet and open it: swiping left/right moves between devices and text stays sharp when zoomed in.
- [ ] Edit a label in the Controls Table, export again: the new label is on that device's page.
- [ ] Unplug a stick (or leave it disconnected): its page is still in the export.
- [ ] With an EVO stick in the profile, toggle **Omni** and export again: the EVO page switches to the OTA template.
- [ ] After exporting, the Device View still shows the device that was selected before, and clicking a field still edits that device.
- [ ] Cancel in the Save dialog: nothing is written and no message appears.
- [ ] Your VKB NXT FSM-GA is listed in Device View and gets its own page (it used to find no template).
- [ ] A Gladiator EVO with a SEM attached shows both the stick page and a VKB SEM page in Device View.

### #47: Auto-update

- [ ] Install the 0.12.0 preview build and start it. About 2 seconds after the window opens, nothing pops up (no newer release exists yet), and Config → **Updates** reads "You have the latest version (0.12.0)."
- [ ] Click **Check for Updates**: the button greys out while checking, then a "No Updates" box says you have the latest version.
- [ ] With the network unplugged, click **Check for Updates**: a "Update Check Failed" box appears, the app keeps working, and the Updates line says it couldn't check.
- [ ] Fake an older install: change `VERSION.TXT` in the install folder's `_internal` to `0.10.0` and restart. The **Update Available** dialog opens with the v0.11.0 release notes and **Update Now** / **Later**; the status bar corner shows `v0.10.0 · Update available: v0.11.0` in gold. (Until 0.12.0 is published, the newest release is 0.11.0, so the Update Now items below really install 0.11.0; reinstall the preview build afterwards.)
- [ ] Click **Later**: the app keeps running. Clicking the gold status bar text opens the release page in the browser.
- [ ] With `VERSION.TXT` still faked, restart, load a profile, edit a label without saving, then click **Update Now**: an "Unsaved Changes" warning appears. **No** keeps the app open with the edit intact.
- [ ] Click **Update Now** with nothing unsaved: a download progress bar counts MB up to the installer size, then the app closes, the installer runs with only a progress window (no "already installed" question), and SC Profile Editor reopens on its own (as 0.11.0 for this test).
- [ ] After that update, your settings (theme, SC profiles folder, joystick mapping) and custom labels are unchanged, and the Start Menu shortcut still opens the app.
- [ ] Click **Update Now** then **Cancel** on the progress bar: the download stops, no installer runs, and the Updates line says the download was cancelled.
- [ ] Run the Setup.exe by hand over an existing install (not silently): the "already installed" Yes/No/Cancel box still appears as before.

### #48: Setup saves the SC profiles folder

- [ ] Uninstall SCPE, then in Config note nothing. Run the 0.12.0 preview Setup and on the **Star Citizen Profiles Directory** page pick a different existing folder (e.g. your Mappings folder on another drive). Finish and start the app: Config → **Star Citizen Profiles Directory** shows that folder.
- [ ] Run the same Setup again over it: the page now pre-fills with the folder you picked, not the default.
- [ ] In the app, change the folder in Config and save. Then do an in-app update (or run the Setup with `/SILENT`): afterwards Config still shows the folder you set in the app.

### #50: Window resizes and fits a 1920x1080 screen

- [ ] On a 1920x1080 monitor (or Windows display set to 1920x1080), start the 0.12.0 preview after using an older version: the whole window, including the status bar and the Osiris/Discord/PayPal/Venmo footer, is on screen and the title bar is reachable.
- [ ] Drag the bottom edge up and the bottom-right corner in: the window resizes instead of moving, and can be made noticeably shorter than the screen.
- [ ] With the window short, open **Config**: a scrollbar appears and you can scroll to the last section; with all sticks plugged in, the Connected Devices table is complete.
- [ ] Close the app with the window resized and moved, then reopen it: it opens at the same size and place.
- [ ] Move the window partly off the right or bottom of the screen, close, reopen: it opens fully on screen.
- [ ] Maximize, close, reopen: it opens maximized.

### #51: Logitech X52, X52 Pro and X56 templates

No one on the team owns these sticks, so most items run in mock mode. Ask a player with the hardware to do the last items on the preview build.

- [ ] Run `python src/main.py --mock-joysticks tests/fixtures/profiles/logitech_x56.xml` (or start the preview build normally and load that file). Device View lists **Logitech/Saitek X56 Stick** and **Logitech/Saitek X56 Throttle**, each page shows its own half of the sheet with the other half faded, and the stick page fills Hat 2 with the strafe actions.
- [ ] Load `tests/fixtures/profiles/logitech_x52_pro.xml`: Device View lists only **Logitech/Saitek X52 Pro** (not the plain X52 as well). Grey captions read like `i (clutch) · btn 31`, the i box shows decoupled mode, and **Main Axes → Throttle (Z)** shows the forward strafe action.
- [ ] Load `tests/fixtures/profiles/logitech_x52.xml`: only **Logitech/Saitek X52** is listed; the MFD wheel captions read "X52 Pro only" and those boxes stay empty.
- [ ] Click a white box (e.g. X52 Fire A): the Remap dialog opens for that button. Click a grey caption box: nothing opens.
- [ ] Remap an X56 throttle button with **Detect Input** by clicking a button in the Virtual Joysticks window: the new label appears in the matching box.
- [ ] **Export All Devices…** with the X56 fixture: two pages, `… X56 Stick · js1` and `… X56 Throttle · js2`.
- [ ] Your own VKB setup still lists the same Device View entries as before (left/right sticks, SEM, FSM-GA).
- [ ] On real hardware (a player): each stick is matched without renaming anything, and pressing a few buttons with **Detect Input** (trigger, i/clutch, a throttle hat direction, an MFD wheel on the Pro, an X56 TGL and SW switch, the X56 SLD slider) lands in the box with that caption. Report any that land elsewhere.

### #52: X56 tester fixes (sticks saved into the profile, Add Device, js assignment)

Mock mode stands in for the tester's X56: `python src/main.py --mock-joysticks tests/fixtures/mock_devices/logitech_x56_throttle_first.json` (throttle listed first, as on their PC).

- [ ] Config tab: set js1 = X-56 Rhino Stick, js2 = X-56 Rhino Throttle, click **Save Configuration**. Switch to Controls Table and back: both boxes still show the sticks. Restart the app: they still do.
- [ ] **Load Preset Profile → Hotas X56**. The summary lists `Joystick 1: Saitek Pro Flight X-56 Rhino Stick` and `Joystick 2: … Throttle` (not "Joystick"), no "Profile Devices Not Connected" box appears, and Device View lists the X56 Stick and Throttle with filled boxes.
- [ ] **Save Profile**, then **Import Profile XML** the saved file: the same two sticks are listed, Device View is filled, and **Check Profile** shows both slots ✓ with no "doesn't say which stick" problem.
- [ ] Swap js1/js2 in the Config tab and **Save Configuration** with that profile loaded: the success box says the loaded profile now uses these numbers, the summary swaps the names, and Save is enabled.
- [ ] Load an older saved profile that shows "Joystick 1/2": the summary names the sticks, **Save Profile** is enabled, and saving writes them.
- [ ] **Add Device to Profile** opens (no import error). Sticks already in the profile aren't offered, and the slot list only has empty slots. Adding one to an empty slot shows it in Device View right away.
- [ ] With no js assignment saved (Config boxes on None, then Save Configuration), load the X56 preset: the summary shows plain "Joystick 1/2" (SCPE doesn't guess from detection order), and Device View lists the connected sticks.
- [ ] Save an assignment with js3 set to a stick, unplug it (or in mock mode drop it from the devices file) and restart: js3 still shows it, and **Refresh Devices** and Save Configuration keep it. Do the same with every assigned stick unplugged: the assignment is still there after a restart.
- [ ] With no js assignment saved and both X56 sticks plugged in, load the X56 preset: no "Profile Devices Not Connected" box, and Device View shows both sticks' bindings using the Config tab's on-screen js numbers.
- [ ] Two identical sticks plugged in: Add Device can give the second one its own slot.
- [ ] **New Profile**: the Device filter lists both X56 sticks as well as Keyboard and Mouse.
- [ ] Config → SC profiles **Browse…**, pick a folder, don't click Save SC Directory. **Import Profile XML** opens in that folder, and after a restart the folder is still shown.
- [ ] Your own VKB profile still loads with the same device names, Device View entries and Check Profile result as before.
- [ ] On real hardware (the X56 tester): the steps above on the preview build, without admin rights.

### #43: Button-only and axis-only sticks detected

- [ ] With the VKB FSM-GA and standalone NXT SEM plugged in, **Config → Connected Devices** lists both.
- [ ] Device View (with **Show disconnected devices** off) lists **VKB FSM-GA** and **VKB SEM (Standalone)** and shows their labels.
- [ ] Remap a FSM-GA button with **Detect Input**: the press is detected as the right jsN button.
- [ ] If you have axis-only pedals (e.g. VPC rudder pedals with no buttons), they show in Connected Devices too.
