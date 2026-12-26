"""
Naming a profile's anonymous joystick slots, and saving those names.

Covers the X56 tester report (2026-12-23): a preset or saved layout with
"Joystick 1" / "Joystick 2" and no <options Product> lines never learned
which stick each slot was, so Device View was blank, Check Profile showed
empty slots, and saving didn't write the sticks into the file.
"""

import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from models.profile_model import ControlProfile, Device
from parser.xml_parser import ProfileParser
from exporters.xml_exporter import export_profile
from utils.profile_devices import (apply_slot_mapping, make_product_string,
                                   name_unnamed_joystick_slots, template_product_string)

STICK = "Saitek Pro Flight X-56 Rhino Stick"
THROTTLE = "Saitek Pro Flight X-56 Rhino Throttle"
STICK_VP = (0x0738, 0x2221)
THROTTLE_VP = (0x0738, 0xA221)
# What the tester's Config tab showed: pygame put the throttle first.
CONNECTED = [
    {"type": "keyboard", "instance": 1, "name": "Keyboard"},
    {"type": "joystick", "instance": 1, "name": THROTTLE, "vid_pid": THROTTLE_VP},
    {"type": "joystick", "instance": 2, "name": STICK, "vid_pid": STICK_VP},
]
X56_PRESET = os.path.join(ROOT, "default-bindings", "presets", "layout_hotas_x56.xml")


def _anon_profile():
    return ControlProfile(
        profile_name="x56_sc",
        devices=[Device("keyboard", 1), Device("mouse", 1),
                 Device("joystick", 2), Device("joystick", 1)],
        action_maps=[], categories=[])


def _stick(profile, n):
    return next(d for d in profile.devices if d.device_type == "joystick" and d.instance == n)


class NameUnnamedSlotsTests(unittest.TestCase):
    def test_config_mapping_names_the_slots(self):
        profile = _anon_profile()
        mapping = {"js1": {"name": STICK, "vid_pid": None}, "js2": {"name": THROTTLE, "vid_pid": None}}
        filled = name_unnamed_joystick_slots(profile, mapping, CONNECTED)
        self.assertEqual(len(filled), 2)
        self.assertEqual(_stick(profile, 1).product_name, STICK)
        self.assertEqual(_stick(profile, 1).vid_pid, STICK_VP)
        self.assertIn("{22210738-0000-0000-0000-504944564944}", _stick(profile, 1).product_id)
        self.assertEqual(_stick(profile, 2).product_name, THROTTLE)

    def test_without_mapping_detection_order_is_not_a_guess(self):
        # pygame lists the throttle first; that says nothing about which
        # stick the preset's js1 bindings were for
        profile = _anon_profile()
        self.assertEqual(name_unnamed_joystick_slots(profile, {}, CONNECTED), [])
        self.assertIsNone(_stick(profile, 1).product_name)
        self.assertIsNone(_stick(profile, 2).product_name)

    def test_without_mapping_one_slot_one_stick_is_named(self):
        profile = ControlProfile("p", [Device("keyboard", 1), Device("joystick", 1)], [], [])
        name_unnamed_joystick_slots(profile, {}, [CONNECTED[2]])
        self.assertEqual(_stick(profile, 1).product_name, STICK)

    def test_named_slots_are_left_alone_and_never_duplicated(self):
        profile = _anon_profile()
        _stick(profile, 1).product_name = STICK
        # Mapping wants the stick on js2 too; js1 already holds it.
        mapping = {"js2": {"name": STICK, "vid_pid": None}}
        name_unnamed_joystick_slots(profile, mapping, CONNECTED)
        self.assertEqual(_stick(profile, 1).product_name, STICK)
        self.assertIsNone(_stick(profile, 2).product_name)

    def test_disconnected_mapping_uses_stored_vid_pid(self):
        profile = _anon_profile()
        mapping = {"js1": {"name": STICK, "vid_pid": STICK_VP}}
        name_unnamed_joystick_slots(profile, mapping, [])
        self.assertEqual(_stick(profile, 1).vid_pid, STICK_VP)
        self.assertIsNotNone(_stick(profile, 1).product_id)


class ApplySlotMappingTests(unittest.TestCase):
    def test_swaps_named_slots_to_match_mapping(self):
        profile = _anon_profile()
        name_unnamed_joystick_slots(profile, {"js1": {"name": THROTTLE, "vid_pid": None},
                                              "js2": {"name": STICK, "vid_pid": None}}, CONNECTED)
        mapping = {"js1": {"name": STICK, "vid_pid": None}, "js2": {"name": THROTTLE, "vid_pid": None}}
        changes = apply_slot_mapping(profile, mapping, CONNECTED)
        self.assertEqual(len(changes), 2)
        self.assertEqual(_stick(profile, 1).product_name, STICK)
        self.assertEqual(_stick(profile, 2).product_name, THROTTLE)

    def test_adds_missing_slot(self):
        profile = ControlProfile("p", [Device("keyboard", 1)], [], [])
        apply_slot_mapping(profile, {"js1": {"name": STICK, "vid_pid": None}}, CONNECTED)
        self.assertEqual(_stick(profile, 1).product_name, STICK)

    def test_unchanged_mapping_reports_nothing(self):
        profile = _anon_profile()
        mapping = {"js1": {"name": STICK, "vid_pid": None}}
        apply_slot_mapping(profile, mapping, CONNECTED)
        self.assertEqual(apply_slot_mapping(profile, mapping, CONNECTED), [])


class SaveRoundTripTests(unittest.TestCase):
    def test_x56_preset_reads_its_two_sticks(self):
        # The preset spells the header element <Devices>
        devices = ProfileParser(X56_PRESET, use_bundled_defaults=True).parse().devices
        sticks = sorted(d.instance for d in devices if d.device_type == "joystick")
        self.assertEqual(sticks, [1, 2])

    def test_named_slots_survive_save_and_reload(self):
        profile = ProfileParser(X56_PRESET, use_bundled_defaults=True).parse()
        mapping = {"js1": {"name": STICK, "vid_pid": None}, "js2": {"name": THROTTLE, "vid_pid": None}}
        name_unnamed_joystick_slots(profile, mapping, CONNECTED)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "layout_x56_sc.xml")
            self.assertTrue(export_profile(profile, X56_PRESET, out))

            root = ET.parse(out).getroot()
            products = {o.get("instance"): o.get("Product") for o in root.findall("options")
                        if o.get("type") == "joystick"}
            self.assertIn(STICK, products["1"])
            self.assertIn(THROTTLE, products["2"])
            # The preset's existing js2 <options> line keeps its axis setting
            js2 = [o for o in root.findall("options") if o.get("type") == "joystick" and o.get("instance") == "2"]
            self.assertEqual(len(js2), 1)
            self.assertIsNotNone(js2[0].find("flight_move_strafe_longitudinal"))
            # No second <devices> block next to the preset's <Devices>
            header = root.find("CustomisationUIHeader")
            self.assertEqual(len([c for c in header if c.tag.lower() == "devices"]), 1)

            reloaded = ProfileParser(out, use_bundled_defaults=True).parse()
            self.assertEqual(_stick(reloaded, 1).product_name, STICK)
            self.assertEqual(_stick(reloaded, 1).vid_pid, STICK_VP)
            self.assertEqual(_stick(reloaded, 2).vid_pid, THROTTLE_VP)


    def test_cleared_slot_loses_its_old_product_on_save(self):
        profile = ProfileParser(X56_PRESET, use_bundled_defaults=True).parse()
        both = {"js1": {"name": STICK, "vid_pid": None}, "js2": {"name": THROTTLE, "vid_pid": None}}
        name_unnamed_joystick_slots(profile, both, CONNECTED)
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "first.xml")
            self.assertTrue(export_profile(profile, X56_PRESET, first))
            profile = ProfileParser(first, use_bundled_defaults=True).parse()
            # Move the stick to js2 only: js1 is cleared
            apply_slot_mapping(profile, {"js2": {"name": STICK, "vid_pid": None}}, CONNECTED)
            self.assertIsNone(_stick(profile, 1).product_name)
            second = os.path.join(tmp, "second.xml")
            self.assertTrue(export_profile(profile, first, second))
            reloaded = ProfileParser(second, use_bundled_defaults=True).parse()
            self.assertIsNone(_stick(reloaded, 1).product_name)
            self.assertEqual(_stick(reloaded, 2).product_name, STICK)
            names = [d.product_name for d in reloaded.devices if d.device_type == "joystick"]
            self.assertEqual(names.count(STICK), 1)


    def test_slot_naming_same_stick_without_id_keeps_its_product(self):
        profile = ProfileParser(X56_PRESET, use_bundled_defaults=True).parse()
        name_unnamed_joystick_slots(profile, {"js1": {"name": STICK, "vid_pid": None}}, CONNECTED)
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "first.xml")
            self.assertTrue(export_profile(profile, X56_PRESET, first))
            profile = ProfileParser(first, use_bundled_defaults=True).parse()
            # Same stick, but its ID is no longer known (e.g. unplugged, old pin)
            _stick(profile, 1).product_id = None
            _stick(profile, 1).vid_pid = None
            second = os.path.join(tmp, "second.xml")
            self.assertTrue(export_profile(profile, first, second))
            reloaded = ProfileParser(second, use_bundled_defaults=True).parse()
            self.assertEqual(_stick(reloaded, 1).vid_pid, STICK_VP)


class TemplateAndImportTests(unittest.TestCase):
    def test_template_product_ids_become_sc_product_strings(self):
        product, vid_pid = template_product_string("Logitech/Saitek X56 Stick",
                                                   ["22210738-0000-0000-0000-504944564944"])
        self.assertEqual(vid_pid, STICK_VP)
        self.assertEqual(product, make_product_string("Logitech/Saitek X56 Stick", STICK_VP))

    def test_config_tab_has_no_import_from_main(self):
        # "Add Device to Profile" crashed: src.main has no get_resource_path
        with open(os.path.join(ROOT, "src", "gui", "config_tab.py"), encoding="utf-8") as f:
            source = f.read()
        self.assertIsNone(re.search(r"from\s+src\.main\s+import", source))
        from utils.resource_path import get_resource_path
        self.assertTrue(os.path.isdir(get_resource_path("visual-templates")))


if __name__ == "__main__":
    unittest.main()
