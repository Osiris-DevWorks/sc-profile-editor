# Changelog

**Version:** 0.8.0
**Date:** In Development
**For:** Users and developers - Version history and release notes

All notable changes to SC Profile Editor will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Auto-update** (#47) — SC Profile Editor now checks GitHub for a newer release each time it starts (and from a new **Check for Updates** button in the Config tab's **Updates** section). When one is out, a dialog shows its release notes; **Update Now** downloads the installer with a progress bar, closes the app, installs the update silently and reopens it. It warns first if the profile has unsaved changes. The status bar's version turns gold when an update is available and opens the release page when clicked. The installer is only downloaded from this project's GitHub releases and is checked against GitHub's SHA-256 checksum before it runs. Ported from Smart Citizen's updater. The installer now answers its "already installed" question with Yes on a silent run, so it no longer stops an unattended upgrade. 0.11.0 and earlier have no updater, so 0.12.0 itself is installed by hand.
- **Logitech/Saitek X52, X52 Pro and X56 templates** (#51) — Device View and Export All Devices now have diagrams for these sticks, drawn by a community player. The X52 and X52 Pro share one diagram with their own button numbers; each box carries a grey caption naming the button (e.g. `i (clutch) · btn 31`), and boxes for the X52 Pro's MFD wheels read "X52 Pro only" on a plain X52. The X56 stick and throttle are separate devices, so each gets its own page with the other half faded. Stick X/Y/twist and the throttle axes, which had no box on the sheets, were added. Templates match by product ID (X52 06A3:075C/0255, X52 Pro 06A3:0762, X56 0738:2221 and 0738:A221) or by name. Button numbers come from Star Citizen's own presets for these sticks and FlightGear's X52 configs; they have not been checked on real hardware yet. SC's `throttlez` axis name (used by its X52 presets) now fills the Z box.
- **Export All Devices** (#46) — A new **Export All Devices…** button on the Device View tab saves one PDF with a page for every device in the profile that has a template, connected or not. Each page is the filled device diagram (the same one Export Graphic makes), flattened, with a title strip naming the template and its jsN slot and a PDF bookmark, so you can swipe or arrow-key between devices on a tablet or PC. Sticks with a SEM get a page per part; the Omni toggle picks standard or OTA EVO pages. Devices with no template are listed after the export.

### Fixed
- **Sticks weren't saved into the profile, so Device View went blank after reloading** (#52) — Presets, blank profiles and layouts with no `<options Product="…">` line only knew their sticks as "Joystick 1" and "Joystick 2", so Device View showed an empty sheet, Check Profile showed `—` for each slot and the "not connected" warning listed Joystick 1 and 2. Each unnamed slot now takes the stick the Config tab assigns to it (with no assignment, only when there's one slot and one stick), saving writes each stick's Product line and drops it from a slot that was cleared, and **Save Configuration** applies a changed js assignment to the loaded profile. SC's own presets (which spell the header `<Devices>`) now load their sticks too. A slot the profile doesn't name is left out of the "not connected" warning, and Device View shows its bindings using the Config tab's js numbers.
- **Add Device to Profile crashed** (#52) — It failed with "cannot import name 'get_resource_path'". It now opens, offers only empty slots, won't add a stick that already has a slot, fills the profile's existing slot instead of declaring it twice, and records the stick's product ID (or says when it can't).
- **Joystick Number Assignment reset to None** (#52) — The js1/js2/js3 boxes went back to "-- None --" every time the Config tab was shown, and a saved assignment was replaced by detection order at startup. Both now keep the saved assignment, including sticks that are unplugged (Refresh Devices no longer drops them either), and a newly plugged stick takes the first empty slot.
- **Import didn't open in the Star Citizen profiles folder** (#52) — A folder picked with **Browse…** (or typed in) is now saved straight away; before, it was lost unless **Save SC Directory** was clicked.
- **Device filter missing the profile's sticks** (#52) — A new profile's Device filter now lists its joysticks, and the Controls Table names each jsN after the profile's own stick (or "Joystick N" when the slot has none) rather than the PC's detection order.
- **Window couldn't be resized and its bottom was off a 1920x1080 screen** (#50) — The Config tab's height (it grows with every connected stick) set the whole window's minimum height to about 1,200 px, so on an HD monitor the bottom was out of reach and dragging an edge only moved the window. The Config tab now scrolls, the window can be made as short as about 500 px, and it is moved and shrunk to fit the screen it opens on, including a too-tall size saved by an older version.
- **Button-only and axis-only controllers missing from Config and Device View** (#43) — The bundled SDL 2.28.4 (from pygame 2.6.1) skips any DirectInput device with no axes or no buttons, so a VKB FSM-GA panel, a standalone SEM or VPC rudder pedals never showed as connected. SCPE now depends on `pygame-ce`, a drop-in fork with the same `import pygame` API that bundles SDL 2.32. Developers: `pip uninstall pygame` before `pip install -r requirements.txt`, since both install the `pygame` module.
- **Setup ignored the Star Citizen profiles folder you picked** (#48) — The installer's Star Citizen Profiles Directory page now saves the folder to the app's settings, so the Config tab and Import start there. It used to be written from a procedure Inno Setup never calls. An upgrade offers the folder you already have, and a silent install (the in-app updater) leaves it alone.
- **Device View hid sticks whose name has a word starting with L or R** — A device was treated as left- or right-handed whenever its name contained " L" or " R" anywhere, so "Saitek Pro Flight X-56 Rhino Stick" counted as a right-hand stick and no template was shown. Only a whole word (LEFT/RIGHT, L/R, LH/RH) sets the side now. Clicking a template's fixed caption box no longer opens the Remap dialog for a nonsense input.
- **VKB NXT FSM.GA not matched to its template** — The FSM-GA template now matches the `FSM.GA` name the device reports and its product ID, so it shows in Device View.
- **SEM page missing for sticks with a SEM attached** — A "Gladiator EVO L SEM" profile device now lists its VKB SEM template beside the stick template in Device View, not just the stick.

## [0.11.0] - 2026-11-20

### Fixed
- **Hat/button bindings stuck in "hold" actions (e.g. look left/right/behind)** — The Remap dialog forced `activationMode="press"` onto every non-axis binding it saved. Star Citizen defines the view yaw / look-behind actions as `hold` in `defaultProfile.xml`, so the explicit `press` overrode that and the camera stayed locked after the hat was released. The dialog now defaults to **(Game default)**, which writes no `activationMode` attribute at all, and only emits one when the user explicitly picks `press`, `release`, `hold`, `double_tap` or `tap`. Existing explicit modes in a profile are preserved (case-insensitively).
- **Unit tests failed on a clean checkout** — `tests/test_parser.py` pointed at a gitignored personal profile; it now uses the committed `layout_osiris-vkb-2025-10-25_exported.xml` fixture.
- **Mislabeled Virpil templates** (issue #31) — `VPC MT-50CM3 (Left/Right)` are actually Alpha Prime grip diagrams on a MongoosT-50CM3 base and are now named that way. A dedicated MT-50CM3 **throttle** template still needs to be authored.

### Added
- **Check Profile** — A new header button checks the loaded profile (including unsaved edits) for problems Star Citizen doesn't report: the profile's js1/js2/… devices numbered differently from how this PC currently lists the sticks (so bindings would land on the wrong stick), profile sticks not connected or connected sticks missing from the profile, view/look actions forced to `activationMode="press"` (stuck camera), one input bound to several mode switches, deadzone/saturation tuning stored under a device ID no profile stick has, partly bound hats, bindings on buttons/hats a stick doesn't have, and js1 never cleared so game-default joystick bindings still apply. Most problems come with a **🔧 fix link**, and **Fix all safe ones** applies every fix that needs no choices: drop forced "press" modes, move tuning to the stick's current ID, remove bindings on inputs a stick lacks, and **renumber the profile's js1/js2/… to match this PC** so each binding follows its stick. One-button-several-modes asks which action keeps the button; cleared view actions can be put back on the free hat directions. Fixes load as an unsaved profile to review and save; the original file is never written. On Windows the stick order comes from DirectInput (the order the game uses, via `ctypes`, no new dependency); elsewhere from pygame, and in `--mock-joysticks` mode from the virtual sticks, so it is testable without hardware. **Check again** re-reads the sticks after re-plugging.
- **Develop and test without joysticks attached** — Joystick access now goes through a swappable backend (`src/utils/joystick_backend.py`). Run `python src/main.py --mock-joysticks [devices.json]` (or set `SCPE_MOCK_JOYSTICKS`) to replace real sticks with virtual ones described in a JSON file; a **Virtual Joysticks** panel opens beside the main window, and clicking its buttons, hats and axis sliders feeds the Remap dialog's *Detect Input* exactly as a real stick would. Presets in `tests/fixtures/mock_devices/` carry the VID/PID of the sticks in `example-profiles/`, so Config-tab mapping and Device View behave as on the joystick machine. The virtual setup can mirror any SC profile: by default it rebuilds from each profile you open (names, VID/PID, and enough buttons/hats for every binding), **Load setup…** picks any profile or devices file, and `--mock-joysticks` also accepts a profile `.xml`. Input-code translation is now a pure function with unit tests, and scripted fixtures replay recorded event sequences through the real detector loop in pytest. Normal launches are unchanged.
- **Release process ported from smart-citizen** — Long-lived `release/X.Y.Z` integration branches; PRs target the release branch and merging it to `main` is the release trigger. New workflows: `ci.yml` (tests + PyInstaller build verification on every PR to `main`/`release/**`), `release.yml` (on merge to `main`: auto-tags `v{VERSION}` from `VERSION.TXT`, builds the installer, publishes the GitHub Release with the CHANGELOG section as its body, posts to Discord), `installer-preview.yml` (add the `build-installer` label to a PR for a tester installer artifact), `installer-preview-cleanup.yml`, and `release-notify.yml` (manual Discord re-post). `.github/CODEOWNERS` requests review from the maintainer on every PR. `/start_release`, `/pre_release` and `/ship_release` commands walk the cycle with checkpoints; `docs/RELEASE_PROCESS.md` documents it.
- **Scripted build** — `scripts/build/build_exe.py` (PyInstaller `--onedir`, stable `SCProfileEditor.exe` name so shortcuts survive upgrades) and `scripts/build/build_all.bat`. `installer.iss` now reads the version from `VERSION.TXT` at compile time, so `VERSION.TXT` is the single place to bump. `scripts/release_notes.py` extracts a version's CHANGELOG section for the release body. `requirements-dev.txt` holds the test/build deps.

### Changed
- **Copyright holder and publisher** are now Osiris DevWorks, LLC (About tab, installer, LICENSE).
- **PayPal donate link** in the footer points at the new payment page.

## [0.10.1] - 2026-05-11

### Fixed
- **False "Profile Devices Not Connected" warning on hot-plug / enumeration shift** (issue #17) — The disconnected-devices check at profile load gated identity on `pygame.joystick`'s positional `instance` counter, which renumbers whenever a joystick is hot-plugged or USB enumeration order changes. iNgeon's repro: connect T16000 + TWCS, plug in a Logitech Rumblepad, and every profile joystick (including the now-renumbered T16000 and TWCS) is falsely reported as disconnected. Replaced the instance-equality match with VID/PID identity matching — the GUID plumbing v0.10.0 introduced (`directinput_guid.py`, `Device.vid_pid`) is now actually used by the check. Falls back to fuzzy name match (no instance gate) and then to the user's Config-tab js1/js2/js3 pin.

- **New profiles saved without a `<options Product="…">` line for added joysticks** (issue #17, original v0.8.0 report) — `_add_missing_joystick_devices` constructed `Device` objects with only `product_name` set, leaving `product_id` empty. `XMLExporter.create_new_profile` only emits the top-level `<options>` block for devices that have `product_id`, so newly-added joysticks landed in saved XMLs as bare `<joystick instance="N">` entries with no GUID and Star Citizen couldn't bind them. Now synthesizes the SC-format Product string (`"<name> {PIDVID-0000-0000-0000-504944564944}"`) from the VID/PID `InputDetector` already captures, using the existing `make_di_product_guid()` helper. Round-trip verified against the bundled preset format.

### Added
- **Pinned-but-disconnected devices reserved in new profiles** (issue #17, original v0.8.0 report) — Config tab's Device-to-Joystick Mapping now remembers VID/PID per pinned slot via a `device_config_v2` schema (legacy `device_config` key preserved for backwards compatibility with all existing readers). `_add_missing_joystick_devices` walks the v2 mapping and reserves a js slot for any pinned device with a stored VID/PID that isn't physically connected — so a profile authored without your occasional-use gamepad plugged in still gets a valid `<options Product="…">` entry for it. Once we capture a device's identity (any save when the device is connected), it persists across subsequent saves even when unplugged.



### Added
- **Theme System** - Four-theme UI ported from sibling `smart-citizen` for suite-wide visual consistency:
  - Default (deep navy + cyan), Light, Dark, and ODW (navy + antique gold) palettes
  - New "Appearance" section in Config tab for live theme switching with no restart
  - Selection persists via QSettings under the `theme` key
  - Branded *Hyperspace Race* title font loaded from `assets/fonts/`
  - Header buttons recolor per theme via semantic roles (`import`, `new_profile`, `preset`, `save`)
  - Donation/social footer brand colors (PayPal, Venmo, Discord, Osiris) deliberately untouched as brand identity

- **DirectInput Product GUID Resolution** - Device matching now keys on VID/PID identity:
  - New `src/utils/directinput_guid.py` parses both SC profile product GUIDs (`{HHHHHHHH-0000-0000-0000-504944564944}`) and SDL joystick GUIDs (from `pygame.joystick.get_guid()`)
  - `Device.vid_pid` populated by the XML parser; pygame's joystick VID/PID extracted at detection time
  - `DeviceJoystickMapper` has a new `vid_pid_to_js` index — exact-match path tried before legacy fuzzy name matching
  - Should resolve preset-profile errors for unowned devices and similar mismatches caused by name-string variations
  - 15 unit tests cover known devices (T.16000M VID 0x044F PID 0xB10A, VKB Gunfighter SCG/LH) and edge cases (XInput synthetic GUIDs, keyboard/mouse class GUIDs)
  - No new runtime dependencies

- **Visual Template Generator** - New `scripts/generate_pdf_template.py` automates PDF template authoring:
  - `detect` — find label rectangles in a device image (color-based via `--fill-color blue|gray|H,S,V` or edge-based)
  - `detect_paired` — paired-cell layouts (gray label + white-bordered mapping cells, X52-style)
  - `auto_map` — OCR identifier strips with Tesseract and auto-populate `field_mapping.json` with parsed JOY_X / POV1_X / JOY_RZ+ codes
  - `key` — render an index PNG showing each detected cell's field name for review
  - `generate` — produce the final PDF with form fields, respecting any existing `field_mapping.json`
  - 11 unit tests for the JOY_X label parser including high-number-slider boundary cases
  - Documented Tesseract install path for OCR

- **`/issues` Claude command** - Walks every open GitHub issue and produces a triage report grouped by recommended next action

### Changed
- **Header Layout** - Title now stands alone on its own row in the branded font; profile name field and all action buttons share a single row beneath
- **Title Capitalization** - Now reads `STAR CITIZEN PROFILE EDITOR V<version>` in all caps, matching `smart-citizen`'s convention
- **Footer Refresh** - New Discord button between Osiris logo and donation cluster; replaced `paypal.png` and `venmo.png` with current brand assets; added `osiris-eye-glow.png` for future pulse-animation hook
- **GitHub Org Migration** - All `Osiris-RK/...` references migrated to `Osiris-DevWorks/...` across `README.md`, `ABOUT.md`, `docs/RELEASE_PROCESS.md`, and `scripts/discord_notify.py`. Osiris footer button now opens the SCPE GitHub repo (was the Discord invite)
- **Documentation Cleanup** - `CLAUDE.md` and `docs/DEVELOPMENT.md` modernized: removed stale references to nonexistent build scripts (`scripts/build/build_exe.py`, `build_all.bat`), corrected version source-of-truth wording, rewrote build instructions to match the actual flow

### Fixed
- **Hardcoded UI Colors** - Replaced inline color hex strings throughout the UI with palette-aware values so themes apply correctly:
  - `SelectAllDelegate` label-edit cell now inherits `Base`/`Text` palette roles (was hardcoded white/black, broke in dark theme)
  - Status labels (`qtpdf_device_widget`, `input_filter_dialog`) use `[role="secondary"]` QSS rule
  - `RemapDialog` uses `palette(alternate-base)` and `palette(bright-text)` for theme-correct rendering
- **Generator Subcommand Clobbering Mapping** - `scripts/generate_pdf_template.py generate` no longer overwrites an existing `field_mapping.json` (so `auto_map`'s populated mapping survives subsequent generate runs)

## [0.9.1] - 2026-03-24

### Fixed
- **VKB SEM Device Detection** - Fixed standalone VKB SEM module not being detected due to extra whitespace in device names:
  - Root cause: Device names from Windows contained leading/trailing/multiple internal spaces
  - Solution: Normalize whitespace in device name pattern matching (collapse multiple spaces to single)
  - Affects: PDFTemplateManager and Device View template matching
  - Resolves "VKBSim NXT SEM is not detected" popup on profile load

- **Binding Duplication in Profile Overlay** - Fixed critical bug causing bindings to multiply during profile loading:
  - Root cause: Master template (UNBIND_ALL.xml) has multiple unmapped rebind entries per action (e.g., 5 for v_eject: kb1_, mouse1_, gp1_, js1_, js2_)
  - Bug: Overlay logic applied source binding once per template rebind, duplicating user bindings 5x
  - Solution: Track processed actions in overlay, apply source binding only once per action
  - Impact: Profiles now load with correct binding counts (e.g., 4,764 vs 5,320 bindings)
  - Fixes: Bindings no longer multiply on load/save cycles, Device View shows correct count

- **Duplicate SEM Template Entries** - Fixed Device View dropdown showing SEM template twice:
  - Root cause: Both vkb_sem_standalone and vkb_sem matched "VKBSim NXT SEM" device name
  - Solution: Deduplicate dropdown entries by tracking added template names
  - Result: SEM template now appears only once in Device View device selection

## [0.9.0] - 2026-03-24

### Added
- **Remap Dialog Clear All Button** - New dedicated "Clear All" button for quickly unmapping all inputs in a single action
- **File Path Display** - Profile info box now displays the source file path for loaded profiles, improving profile identification

### Fixed
- **Issue #17 - Hot-Swap Device Detection** - Fixed regression where connecting new devices after app launch would fail:
  - Add automatic device refresh when Config tab is shown
  - Devices are now re-detected without requiring manual "Refresh Devices" click
  - Supports connecting new input devices (e.g., Logitech gamepad) after app launch
  - Device View updates automatically when devices change
  - Resolves "Plugged-In Device Not Detected" error on new device connection
- **Duplicate Binding Appending** - Fixed issue where repeated saves would append duplicate bindings on existing actions
- **VKB SEM Button Mapping** - Resolved button collisions in VKB Space Sim Module standalone mode:
  - Reorganized FLAPS button layout (buttons 17-21)
  - Fixed C1 placement (button 17) and SW1 positioning (buttons 25-27)
  - Corrected MODE button mapping and swaps in standalone field mapping
- **VKB Profile Loading** - Fixed field mapping not loading correctly for VKB SEM standalone variant

## [0.8.2] - 2026-02-07

### Fixed
- **XML Export - Missing Actionmaps** - Fixed critical issue where bindings for actionmaps not in source XML were skipped:
  - Root cause: Exporter tried to find actionmap in XML, failed, then skipped binding entirely
  - Solution: Create missing actionmaps in XML during export if they don't exist
  - Bindings now properly saved for all actionmaps, including those added by template system
  - Fixes issue where user-bound actions were being lost during save/reload

- **XML Export - Unbound Actions** - Fixed removal of unbind actions, preventing game interface binding:
  - Root cause: Exporter removed all actions without bindings from XML
  - Solution: Keep ALL actions (bound and unbound) in XML, only remove true duplicates
  - Users can now bind actions through Star Citizen's native interface if desired
  - Profile XML now includes complete action structure for maximum compatibility

- **Device View - PDF Click Detection** - Fixed clicking on PDF buttons not opening remap dialog:
  - Root cause: Device mapper created before joystick devices added to profile, couldn't find devices
  - Solution: Refresh device mapper after auto-detecting joystick devices
  - Ensure joystick devices added to profile on every load (not just new/preset profiles)
  - PDF field click regions now properly populated with correct device mappings
  - Fixed device name string vs Device object type error handling

- **Device View - Device Mapper Updates** - Device mapper now updates when profile devices change:
  - Added `refresh_device_mapper()` method to Device View widget
  - Called after `_add_missing_joystick_devices()` to ensure mapper has current devices
  - Fixes issue where Device View couldn't find devices because mapper was stale

- **Profile Summary - Inflated Action Counts** - Fixed double/triple counting of actions from overlay system:
  - Root cause: Counted all ActionBinding objects (including duplicates from overlay)
  - Solution: Count unique action names instead of duplicate objects
  - "Total Actions Available" now shows ~1085 (not inflated 5299)
  - "Bound Actions" now shows accurate count (deduplicated)

### Changed
- **Device Detection** - Joystick devices now added to all profiles on load:
  - Previously only added during "Create New" or "Load Preset"
  - Now added in `display_profile()` to ensure all profiles have current devices
  - Improves reliability across all profile loading paths

## [0.8.1] - 2026-01-28

### Fixed
- **Issue #25 - Duplicate Actions in XML** - Fixed exponential duplication of action elements:
  - Root cause: Duplicate action elements with same name in actionmap weren't being removed during save
  - Solution: Added first-pass deduplication in update_bindings() before processing
  - Duplicates no longer accumulate with each save/reload cycle
  - Fixes corrupt XML files that users reported with progressively worsening duplicates
- **Issue #17 - Plugged-In Devices Not Detected** - Joystick devices now show immediately when loading profiles:
  - Root cause: Device View populated before joystick devices added to profile
  - Solution: Added `_add_missing_joystick_devices()` helper to auto-detect connected devices
  - New profiles now show all connected devices on creation
  - Preset profiles now show all connected devices on load
  - Device View refreshed after device detection to show current hardware
  - Users no longer need to restart or make a binding to see devices
- **Issue #22 - VKB STECS Input Blocking** - Already fixed in v0.8.0:
  - Input Filtering System provides native solution (no third-party tools needed)
  - Users can now filter the STECS mode selector and other constantly-triggering inputs

### Note
- Issue #24 (General Feedback) - Tracking feedback for future improvements
- Issue #26 (Dynamic Device Mapping) - Feature request for future enhancement (currently limited to 3 devices)

## [0.8.0] - 2026-01-23

### Added
- **Complete Action Registry System** - All 1,085 Star Citizen bindable actions now available:
  - Replaces incomplete blank.xml (643 actions) with complete UNBIND_ALL.xml (1,085 actions)
  - Adds 442 new actions including FPS weapon actions, MFD controls, and vehicle commands
  - Singleton pattern for centralized action management and validation
  - Dynamic action discovery and profile validation
- **Input Filtering System** - Native solution for constantly-triggering inputs:
  - Filter inputs from VKB STECS mode selector and other problematic devices
  - Easy-to-use Config tab UI for managing ignored inputs
  - Persistent filter storage across sessions
  - Applied at 3 detection points (buttons, hats, axes) during input detection

### Fixed
- **Issue #15 - Missing Actions** - All 1,085 Star Citizen actions now accessible:
  - `v_reload_secondary` - Secondary weapon reload
  - `v_ammo_repool` - Ammo repool action
  - Plus 440+ other FPS weapon actions, MFD controls, and vehicle commands
- **Issue #22 - VKB STECS Mode Selector Blocking** - Native input filtering solves blocking:
  - STECS mode selector no longer blocks input detection
  - User-friendly filter management eliminates need for third-party tools (HidHide, vJoy, GremlinEx)
- **Analog Axis Constant Rotation** - Fixed pitch/yaw/roll constantly rotating in-game:
  - Removed incorrect `activationMode="press"` from analog inputs
  - Proper handling of continuous axes and sliders
  - All joystick axes (x, y, z, rotz, rotx, roty, sliders) work correctly

### Changed
- **Profile Parser** - Now uses Action Registry instead of blank.xml for template:
  - Gets master template from registry at runtime
  - Complete action coverage for all profile types (new, preset, imported)

## [0.7.5] - 2026-01-06

### Fixed
- **Issue #15 - Device View Hat Switch, Axis, and Slider Labels** - Hat, axis, and slider fields now display action labels in Device View:
  - Fixed field mapping structure for Thrustmaster T.16000 and TWCS Throttle templates
  - Separated button, hat, and axis mappings into distinct sections (button_mapping, hat_mapping, axis_mapping)
  - Fixed `map_pdf_field_to_input_code()` to check all three mapping types instead of only button_mapping
  - Hat fields (up/down/left/right) now properly map to input codes and display labels
  - Axis fields (x, y, z, rotz) now properly map to input codes and display labels
  - Slider fields now properly map to input codes and display labels
- **PDF Field Population Regex** - Fixed regex patterns in `populate_pdf()` to handle all field types:
  - Updated axis regex to capture numbered axes (e.g., `js1_axis_x`, `js1_axis_y`, `js1_axis_rotz`)
  - Updated slider regex to capture numbered sliders (e.g., `js1_slider1`, `js1_slider2`)
  - Added optional `axis_` prefix handling for flexibility in future device templates
- **Device View Tooltips and Clicks** - Hat, axis, and slider fields now fully functional:
  - Tooltips appear when hovering over fields with multiple actions
  - Fields are clickable and open the RemapDialog for editing
  - All controls (buttons, hats, axes, sliders) now work consistently in Device View

## [0.7.4] - 2025-12-27

### Added
- **Complete Action Structure for All Profiles** - Master template overlay system:
  - All profiles now load with complete action structure (621 actions) using blank.xml as master template
  - Profile loading now overlays user customizations onto the blank template at runtime
  - Ensures all profiles have every bindable action available for customization
  - Works for presets, imported profiles, and user-created profiles
- **All Official Star Citizen Preset Profiles** - Bundled with the application:
  - All preset profiles from Star Citizen are included and accessible via the "Load Preset Profile" button
  - Presets include common controller configurations (keyboard/mouse, HOTAS, etc.)
  - Quick-load functionality for instant access to official starting configurations
  - All presets now load with complete 621-action structure via the overlay system

### Changed
- **Profile Loading System** - New overlay-based architecture:
  - Replaced merge defaults system with runtime overlay using blank.xml as master template
  - Profiles always use blank.xml as base structure with source customizations overlaid
  - Removed "Merge default bindings" setting and toggle (always active via overlay system)
  - Simplified Config tab by disabling deprecated merge defaults checkbox
  - Main loading logic simplified - no longer conditional based on settings
  - `default-bindings/actionmaps.xml` now only used as fallback if blank.xml unavailable
  - ProfileParser gracefully falls back to legacy behavior if blank.xml is missing

### Fixed
- **Issue #16** - Keyboard & Mouse preset now loads all 621 actions instead of just 26:
  - Preset file updated to use complete action structure via overlay system
  - Bindings now include all keyboard and mouse actions that can be mapped
  - Updated preset contains 56 mapped keyboard/mouse inputs plus 565 unmapped placeholders
- **Issue #15 - Input Detection Space Bar Hang** - Space bar (and other keys) no longer cause "Detect Input" dialog to hang:
  - Root cause: pynput keyboard listeners were not stopping when `listener.stop()` was called from within their own callback
  - Solution: Moved listener cleanup to main detection loop instead of callbacks
  - Main loop now sets `stop_listeners_flag` when input detected, then stops all listeners from outside callback context
  - Added 100ms delay after stopping listeners to ensure they fully halt
  - Space bar now detects immediately and closes dialog without hanging
- **Issue #15 - New Profiles Missing Joystick Devices** - New profiles now include connected joystick devices in header:
  - When creating new profile from blank.xml, app now auto-detects connected joystick devices
  - Joystick Device objects added to profile.devices list during creation
  - New profiles now preserve complete device configuration (not just keyboard)
  - Consistent with preset profile behavior

## [0.7.3] - 2025-12-24

### Added
- **Button Already Mapped Dialog** - Confirmation dialog in Controls Table:
  - When editing a binding in Controls Table, if the selected button is already mapped to other actions, a confirmation dialog appears
  - Lists all actions currently mapped to the button
  - Allows user to confirm the mapping change or cancel
  - Helps prevent accidental multi-action bindings by making conflicts visible

### Fixed
- **Virpil MT-50CM2 Device Matching** - Added support for MT-50CM2 hardware variant:
  - Extended device match patterns to recognize both MT-50CM2 and MT-50CM3 versions
  - Left and right stick templates now match correctly for both hardware versions

## [0.7.2] - 2025-12-24

### Added
- **Virpil MongoosT-50CM3 Device Support** - Complete templates for left and right stick variants:
  - VPC MT-50CM3 (Left) - 32-button joystick template with slider control
  - VPC MT-50CM3 (Right) - 32-button joystick template with slider control
  - Interactive PDF templates with form fields for all button mappings
  - Comprehensive device matching patterns for various device name variations
  - Full field_mapping.json files with button-to-axis mappings
- **Single Instance Protection** - Application now prevents multiple instances:
  - Warning dialog if user tries to launch app while it's already running
  - Brings existing window to focus if another instance is attempted
  - Uses Qt LocalServer for cross-platform support

### Changed
- **Template Registry**: Updated with Virpil device entries and field mapping references
- **Device Template Build**: Now includes 21 device templates (up from 19)

## [0.7.1] - 2025-12-23

### Added
- **System Tray Integration** - Minimize-to-tray functionality:
  - New "System Tray" section in Config tab to enable/disable minimize-to-tray behavior
  - Minimize-to-tray setting defaults to disabled for backward compatibility
  - System tray icon always visible when app is running
  - Right-click tray menu with "Show" and "Exit" options
  - Click tray icon to restore window from tray
  - Notification balloon on first minimize-to-tray (educates users about the feature)
  - Tray icon setting persisted across app restarts

### Fixed
- **Device template matching** - Fixed T.16000M and TWCS duplicate templates:
  - Removed overly broad "T.16000M Throttle" pattern from TWCS Throttle template
  - Device matching now more precise, preventing false template matches
  - Device View dropdown now shows correct number of templates (T.16000M and TWCS separately, not duplicated)
- **Device extraction** - Fixed device detection for preset profiles:
  - Enhanced get_devices() to extract from `<options>` elements in `<ActionProfiles>` for preset profiles
  - Preset profiles without CustomisationUIHeader now correctly extract T.16000M and TWCS devices
  - Device View properly populates and displays templates for preset configurations
- **Input Binding Dialog Layout** - Reorganized RemapDialog for better UX:
  - Moved "Current Actions for This Button" section to top of dialog (better visual flow)
  - Moved "Change Input Binding" section below "Current Actions" (logical flow)
  - Swapped "Detect Input" and "Select manually" order - dropdown now comes first
  - "Detect Input" button now positioned to the right of dropdown (closer to OK button)
  - Improved overall dialog usability

### Changed
- **Window icon** - Set application window icon to match system tray icon for visual consistency

## [0.7.0] - 2025-12-12

### Added
- **Thrustmaster Device Templates** - Initial support for Thrustmaster HOTAS systems:
  - Thrustmaster T.16000M FCS Joystick - Complete with 16 buttons, hat switch, and 6-axis support
  - Thrustmaster TWCS Throttle Unit - Complete with 14 buttons, hat switch, and 4-axis support
  - Both templates include comprehensive field_mapping.json for button/axis mapping
- **Build System Enhancements**:
  - `.build-ignore` file support for excluding incomplete templates from builds and installers
  - Installer now copies from build output (dist/) instead of source, ensuring only complete templates are packaged
  - Incomplete templates remain in repository for future 0.7.x releases
- **Documentation Improvements**:
  - Comprehensive field_mapping.json documentation for complex button layouts and custom mappings
  - .build-ignore file usage guide for managing template development lifecycle
  - v0.7.0 Development Plan with completion workflow for remaining devices
  - Consistent Version/Date/For headers across all documentation
  - Clarified template completion workflow in CREATING_PDF_TEMPLATES.md

### Changed
- **Template Registry** - Updated to include new Thrustmaster device patterns for device matching
- **Development Workflow** - Established clear separation between complete (released) and incomplete (0.7.x development) templates

### Known Limitations for Future Releases (0.7.x)
Remaining incomplete device templates planned for 0.7.x versions (marked with `.build-ignore`):
- VKB STECS Throttle with variants (ATEM, Space Throttle Grip Left/Right, STEM module)
- VKB Throttle Quadrant V (standard and WW2 module)
- Virpil MongoosT-50CM3 (Left and Right stick variants)
These templates have PDF assets and need field mapping refinement before inclusion.

## [0.6.1] - 2025-12-03

### Added
- **Keyboard modifier support** - Full support for Ctrl, Alt, and Shift key modifiers:
  - Detect and generate modifier key combinations (Ctrl+A, Alt+P, Shift+Down, etc.)
  - Support for left and right modifier keys (lctrl, rctrl, lalt, ralt, lshift, rshift)
  - Automatic detection when using "Detect Input" button in RemapDialog
  - Correct handling of Ctrl+letter combinations (maps control characters back to letters)
  - Support for AltGr (Right Alt) on non-US keyboards
  - Input codes format: `kb1_{modifier}+{key}` (e.g., `kb1_lctrl+a`)
  - Human-readable display: "Keyboard Left Ctrl+A", "Keyboard Right Alt+P", etc.
- **Device Configuration Tab** (new "Config" tab):
  - View all connected devices with type, product name, and instance number
  - "Refresh Devices" button to re-detect connected devices
  - Configure device-to-joystick mappings (js1, js2, js3, etc.)
  - "Auto-Populate from Connected Devices" button to automatically map connected joysticks
  - "Save Configuration" button to persist device mappings to settings
  - Star Citizen profiles directory configuration with browse button
  - Helps maintain consistent bindings when devices connect in different order
- **Device hot-swap detection** - Devices plugged in after app startup are now detected:
  - Pygame joystick module reinitialized on each device refresh
  - Disconnected devices completely removed from connected list (no "(unavailable)" placeholders)
  - Device mapping automatically cleaned when devices disconnect
- **Device View enhancements**:
  - Always show profile devices with [DISCONNECTED] suffix when not connected
  - Warning popup when loading profile with disconnected devices
  - Status bar shows connection count (e.g., "3/5 connected")
  - "Show all templates" toggle to view unsupported devices (for manual selection)
- **Device View UX improvements**:
  - Hide "Change Input Binding" section when editing from Device View (input already determined by button clicked)
  - Cleaner, more focused dialog for managing actions on a specific button
- **Action rebinding dialog enhancements**:
  - Three-option dialog: Move, Duplicate, or Cancel
  - Move: Remove action from original button and bind to new one
  - Duplicate: Keep action on original button and add to new one (supports Star Citizen's multi-button mappings)
  - Makes it clear what action is being taken when rebinding
- **Duplicate action deduplication**:
  - Remove duplicate actions from "ALL" category dropdown
  - Remove duplicate actions from individual category dropdowns
  - Same action appearing in multiple maps or with multiple bindings now shown only once
  - Cleaner action selection experience with 585 unique actions instead of 621

### Fixed
- Fixed keyboard input detection that stopped working when editing mappings from control table (modal dialogs suppressed pynput listeners)
- Fixed joystick input detection to use pygame instead of unavailable python-dinput
- Fixed control table showing wrong device (now uses actual connected hardware instead of profile device)
- Fixed device filter missing keyboard and mouse options (now always shown)
- Fixed input detection not applying device mapping from Config tab (detected input now remapped based on configuration)
- Fixed Ctrl+letter modifier detection that was mapping to control characters (showing as squares/rectangles)
- Fixed AltGr (Right Alt on non-US keyboards) blocking regular key input detection
- Fixed duplicate actions appearing in "ALL" and category action dropdowns
- Fixed disconnected devices not being removed from mapping list (now completely removed when device disconnect detected)
- Fixed device not appearing in list after hot-plugging (now redetects on each refresh)

## [0.6.0] - 2025-11-19

### Added
- **Table-based input binding** - Direct input editing from Controls Table view:
  - New "Label" column for editable action labels (double-click to edit)
  - New "Input" column showing human-readable input descriptions with raw codes in tooltip
  - New "Edit" column with pencil icon buttons for each row
  - Click Edit button to open RemapDialog for that specific input/action
  - Supports full multi-action button editing from table interface
- **Enhanced RemapDialog with input selection**:
  - "Change Input Binding" group box at top of dialog
  - "Detect Input" button for automatic input detection
  - Searchable dropdown with all available inputs organized by device type
  - Manual input code selection from comprehensive list of keyboard, mouse, and joystick inputs
  - Automatically updates Device column when input binding changes
- **Device Configuration Tab** (new "Config" tab):
  - View all connected devices with type, product name, and instance number
  - "Refresh Devices" button to re-detect connected devices
  - Configure device-to-joystick mappings (js1, js2, js3, etc.)
  - "Save Configuration" button to persist device mappings to QSettings
  - Helps maintain consistent bindings when devices connect in different order
- **New Profile button**:
  - Quick create new profile from blank.xml without file dialog
  - Useful for starting fresh profiles with all 621 available actions
  - Default filename pattern suggested for new profiles
- **Device configuration persistence**:
  - New settings methods: get_device_config(), set_device_config(), clear_device_config()
  - Device mappings stored in QSettings for persistence across sessions

### Changed
- **Table column restructure**:
  - Renamed "Action Map" column to "Action Category"
  - Consolidated input display: removed separate "Input Code" and "Input Label" columns
  - New single "Input" column shows human-readable text with raw code in tooltip
  - Default view now includes: Action Category, Label, Input, Device, Edit (5 columns)
  - Detailed view adds original "Action" column (6 columns)
- **RemapDialog improvements**:
  - Now accepts input_code string parameter instead of binding object
  - Uses bindings_changed signal (plural) for consistency with multi-action support
  - Context menu updated to use new RemapDialog API
- **Main window toolbar**:
  - "New Profile" button added between "Import Profile XML" and export buttons

### Fixed
- **Context menu remapping** - Updated to use bindings_changed signal from RemapDialog

### Technical
- All input code dropdown items generated dynamically from available devices
- Input codes include: keyboard (99 keys), mouse (7 buttons), joystick buttons/axes/hats
- Device auto-update works automatically when UI refreshes after input change

---

## [0.5.1] - 2025-11-18

### Added
- **Multi-action button tooltips** - Buttons with multiple actions now display a tooltip showing all assigned actions
- **Enhanced action list in BLANK profile** - Added 564 missing actions from other profiles:
  - Profile now includes all 621 actions across 39 action maps
  - Enables full action discovery when mapping buttons in any profile
- **Action label truncation** - Long action labels in table view are now truncated with ellipsis when they exceed cell width
  - Allows viewing full label by hovering over truncated text

### Fixed
- **Fixed rebind warning for unbound actions** - Unbound actions (with input ending in underscore like "js1_ ") no longer trigger rebind confirmation dialog:
  - Only shows warning when action is actually bound to a different input
  - Uses `rstrip()` to properly detect unbound actions with trailing whitespace
- **Improved stability** - Added comprehensive debug logging throughout RemapDialog for better crash diagnostics

### Changed
- **BLANK profile renamed** - Changed from `layout_BLANK_exported.xml` to `blank.xml` for consistency
- **Tooltip behavior tuning** - Improved multi-action button tooltip display and duplicate mapping handling

---

## [0.5.0] - 2025-11-14

### Added
- **Input detection feature** - Users can now detect inputs with a "Detect Input" button in the remap dialog:
  - Automatically detects joystick button presses and axis movements
  - Detects keyboard key presses
  - Detects mouse button clicks
  - Supports 10-second detection timeout with cancel option
  - Uses lightweight python-dinput (joystick) and pynput (keyboard/mouse) libraries

### Changed
- **Dependency updates** - Replaced pygame with lighter alternatives:
  - Removed: pygame (20-30 MB)
  - Added: python-dinput (~2 MB) for Windows joystick detection
  - Added: pynput (~3 MB) for keyboard and mouse detection
- **Removed WebEngine modules** - Dropped unused Chromium-based PDF viewer:
  - Removed QtWebEngine and QtWebChannel from build (saves ~150 MB)
  - Application now uses QtPdf exclusively for PDF viewing
  - Reduced installer size from 256 MB to ~110 MB (57% reduction!)
- **Build optimization** - Excluded 25+ unused Qt6 modules:
  - Removed: QtTest, QtSql, QtBluetooth, QtNfc, Qt3D*, QtCharts, QtDataVisualization, QtMultimedia, QtPositioning, QtSensors, QtSerialPort, QtSvg, QtQuick, QtQml, QtHelp, QtDesigner, QtDBus, QtRemoteObjects, QtWebSockets, QtLocation, QtOpenGL

### Removed
- **Deleted webengine_pdf_widget.py** - No longer needed after WebEngine removal
- **Removed pygame dependency** - Was not actually used by the application

---

## [0.4.0] - 2025-11-12

### Added
- **About tab** - New tab with project information, Osiris DevWorks placeholder, and acknowledgements:
  - GurningBoose, Hawkwar, Nazgul-Five 'Maverick', Tichro 'BreakPoint', UntoldForce
- **Expanded VKB PDF template library** - Added 19 new VKB device PDF templates:
  - VKB Gladiator SCG (LH/RH, OTA-LH/OTA-RH variants)
  - VKB Gunfighter SCG (LH/RH, OTA-LH/OTA-RH variants)
  - VKB SEM-V variant
  - VKB STECS throttle system (base unit, STEM, ATEM, SpaceThrottleGrip LH/RH)
  - VKB THQ-V, THQ-WW2, THQ-V-WW2 variants

### Changed
- **UI Simplification** - Consolidated device graphics interface:
  - Renamed "Device Graphics (Interactive)" to "Device View"
  - Removed redundant "Device Graphics (SVG)" and "Device Graphics (PDF)" tabs
  - Now uses single interactive PDF viewer for all device graphics
- **Updated tab structure** - Three tabs total: Controls Table, Device View, About
- **Save Profile button** - Now always visible but disabled when no changes made (previously hidden)
- **Documentation restructure** - Reorganized documentation files:
  - README.md now serves as user guide (previously USER_GUIDE.md)
  - Developer documentation moved to docs/DEVELOPMENT.md
  - All .md files except README.md moved to docs/ directory

### Deprecated
- **SVG/PNG template system** - Replaced with PDF-only system
  - Moved deprecated files to `deprecated/` directory:
    - `device_graphics.py` (SVG widget)
    - `pdf_device_graphics_widget.py` (static PDF widget)
    - `ocr_annotator.py` (OCR utilities)
    - `svg_generator.py` (SVG generation)
    - `detect_button_coordinates.py` (OCR-based coordinate detection)
    - All `.png` and `_overlay.svg` template files
- **OCR build configuration** - Removed build_exe_with_ocr.py (no longer needed)
- **Cleaned template_registry.json** - Removed `image` and `overlay` keys (SVG/PNG references)

### Technical
- Updated all documentation (README.md, CLAUDE.md) to reflect PDF-only system
- Simplified build process to single standard build script

## [0.3.0] - 2025-01-08

### Added
- **Expanded device template support** - Added templates for additional VKB devices:
  - VKB F16 MFD (Multi-Function Display)
  - VKB Throttle Quadrant (THQ)
  - VKB Gunfighter MCG Ultimate (MCGU) joystick
- Added example profile (`example-profiles/layout_19APR2025_exported.xml`) for testing

### Changed
- Cleaned up visual-scratch directory (removed temporary development images)
- Updated .gitignore to exclude visual-scratch directory

## [0.2.1] - 2025-10-28

### Fixed
- Fixed label edit loss when toggling "Show Detailed" checkbox during active edit
  - Edits are now properly committed before view mode changes
  - Prevents confusion when reverting to default labels
- Fixed issue with device and action map filters not being preserved when toggling "Show Detailed" checkbox
- Fixed issue with label editing window text bleed-through
- Fixed issue restoring default text in label
- Support for buttons with multiple mappings

### Changed
- Updated CHANGELOG documentation to clarify device template support status (VPC MongoosT-50CM3 Left and Thrustmaster TWCS Throttle are stubs)

## [0.2.0] - 2025-10-26

### Added
- **Expanded device template support** - Added templates for additional HOTAS devices:
  - VKB Gladiator EVO Left (standalone and with Space Sim Module)
  - VKB Space Sim Module (SEM) as separate device
  - Virpil MongoosT-50CM3 Left stick stubs
  - Thrustmaster TWCS Throttle stubs
- Device splitter utility (`device_splitter.py`) for handling composite devices like VKB sticks with SEM modules
- Comprehensive device template creation documentation:
  - `CREATING_DEVICE_TEMPLATES.md` - Step-by-step guide for creating new device templates
  - `OVERLAY_CONVERSION.md` - Guide for converting Inkscape SVG overlays
- Utility scripts for template development:
  - `convert_inkscape_overlay.py` - Convert Inkscape SVG to template format
  - `embed_image_in_svg.py` - Embed device images in SVG overlays
  - `rescale_overlay.py` - Rescale overlay coordinates
- DEVICE_STATUS.md to track template development progress across devices

### Changed
- Updated .gitignore to exclude scratch/working directories and binary artifacts

## [0.1.1] - 2025-10-24

### Added
- Version management system with automatic version incrementing in build scripts
- Version display in window title, main header, and Help dialog
- CHANGELOG.md to track version history

### Changed
- Unified UI: Moved "Export Graphic" button to main header alongside other export buttons
- Export Graphic button now intelligently enables/disables based on graphic availability

### Fixed
- Fixed label edit loss when toggling "Show Detailed" checkbox during active edit
  - Edits are now properly committed before view mode changes
  - Prevents confusion when reverting to default labels
- Fixed label revert not working (deleting label text now properly reverts to global/auto-generated)
  - Removed incorrect text clearing on double-click that was interfering with revert
  - Labels now correctly fall back to global defaults or auto-generated names

### Removed
- Export Graphic button from Device Graphics tab (now in main header)
- Unused PyInstaller .spec files (now using Python build scripts exclusively)

## [0.1.0] - 2025-10-23

### Added
- Initial release of SC Profile Editor
- Import and parse Star Citizen control profile XML files
- Display control bindings in sortable, filterable table
- Edit action labels with custom overrides
- Export profiles to CSV, PDF, and Word formats
- Device graphics visualization with SVG overlay annotations
- Support for VKB Gladiator EVO joystick templates
- Automatic template-based graphic generation
- Filter controls by:
  - Search text (action, input, device)
  - Device type
  - Action map
  - Hide unmapped keys
- Toggle between default and detailed view modes
- Persistent settings (window geometry, last opened profile)
- Auto-load last opened profile on startup
- User guide with comprehensive documentation
- PayPal donation and Discord community links

### Technical Features
- PyQt6-based GUI
- ReportLab PDF generation
- python-docx Word document export
- SVG rendering and template system
- Custom label override system with JSON storage
- Label generator for human-readable action names
- Device template manager
- Settings persistence via QSettings

---

## Version Format

This project uses [Semantic Versioning](https://semver.org/):
- **MAJOR** version for incompatible API changes or major feature overhauls
- **MINOR** version for new functionality in a backward-compatible manner
- **PATCH** version for backward-compatible bug fixes

## How to Update This File

When making changes:

1. Add new entries under `[Unreleased]` in the appropriate category:
   - **Added** for new features
   - **Changed** for changes in existing functionality
   - **Deprecated** for soon-to-be removed features
   - **Removed** for now removed features
   - **Fixed** for any bug fixes
   - **Security** for vulnerability fixes

2. When releasing a new version:
   - Change `[Unreleased]` to `[X.Y.Z] - YYYY-MM-DD`
   - Add a new `[Unreleased]` section at the top
   - Update VERSION.TXT file
   - Create a git tag for the release

## Build Script Version Increment

Use the build scripts with the `--increment` flag to automatically update the version:

```bash
# Increment patch version (0.1.0 -> 0.1.1) for bug fixes
python scripts/build/build_exe.py --increment patch

# Increment minor version (0.1.0 -> 0.2.0) for new features
python scripts/build/build_exe.py --increment minor

# Increment major version (0.1.0 -> 1.0.0) for breaking changes
python scripts/build/build_exe.py --increment major
```
