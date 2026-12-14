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
