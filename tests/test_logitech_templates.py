"""Tests for the Logitech/Saitek X52, X52 Pro and X56 device templates.

Nobody on the team owns these sticks, so these checks stand in for the
hardware: the registry finds the right template from a profile's Product
GUID or name, every PDF field has a mapping (and every mapping a field), and
SC's own presets for these sticks fill the expected boxes.
"""
import logging
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

import pymupdf

from graphics.pdf_template_manager import PDFTemplateManager
from parser.xml_parser import ProfileParser

TEMPLATES = os.path.join(ROOT, "visual-templates")
FIXTURES = os.path.join(ROOT, "tests", "fixtures", "profiles")
PRESETS = os.path.join(ROOT, "default-bindings", "presets")

# (template id, product GUID, a device name as Windows reports it)
DEVICES = [
    ("logitech_x52", "075C06A3-0000-0000-0000-504944564944", "Saitek X52 Flight Control System"),
    ("logitech_x52", "025506A3-0000-0000-0000-504944564944", "Saitek X52 Flight Controller"),
    ("logitech_x52_pro", "076206A3-0000-0000-0000-504944564944", "Saitek X52 Pro Flight Control System"),
    ("logitech_x56_stick", "22210738-0000-0000-0000-504944564944", "Saitek Pro Flight X-56 Rhino Stick"),
    ("logitech_x56_throttle", "A2210738-0000-0000-0000-504944564944", "Saitek Pro Flight X-56 Rhino Throttle"),
]
IDS = sorted({d[0] for d in DEVICES})


def setUpModule():
    logging.disable(logging.CRITICAL)


def tearDownModule():
    logging.disable(logging.NOTSET)


class LogitechTemplateTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mgr = PDFTemplateManager(TEMPLATES)

    def template(self, template_id):
        t = next((t for t in self.mgr.templates if t.id == template_id), None)
        self.assertIsNotNone(t, f"{template_id} missing from template_registry.json")
        return t

    def test_matched_by_product_guid(self):
        for template_id, guid, _name in DEVICES:
            with self.subTest(guid=guid):
                # A name that matches nothing, so only the GUID can find it
                t = self.mgr.find_template("Unnamed stick", f"{{{guid}}}")
                self.assertIsNotNone(t)
                self.assertEqual(t.id, template_id)

    def test_matched_by_name(self):
        names = [(tid, name) for tid, _g, name in DEVICES] + [
            ("logitech_x52", "Logitech X52 H.O.T.A.S."),
            ("logitech_x52_pro", "Logitech X52 Professional H.O.T.A.S."),
            ("logitech_x56_stick", "Logitech X56 H.O.T.A.S. Stick"),
            ("logitech_x56_throttle", "Logitech X56 H.O.T.A.S. Throttle"),
        ]
        for template_id, name in names:
            with self.subTest(name=name):
                t = self.mgr.find_template(name)
                self.assertIsNotNone(t)
                self.assertEqual(t.id, template_id)

    def test_fields_and_mappings_agree(self):
        for template_id in IDS:
            with self.subTest(template=template_id):
                t = self.template(template_id)
                mapping = self.mgr.load_field_mapping(t)
                self.assertIsNotNone(mapping)
                mapped = set()
                for section in ("button_mapping", "hat_mapping", "axis_mapping"):
                    mapped |= set(mapping.get(section, {}))
                doc = pymupdf.open(t.pdf_path)
                fields = {w.field_name for w in doc[0].widgets()}
                doc.close()
                self.assertFalse(mapped - fields, "mapping names fields the PDF lacks")
                unmapped = fields - mapped
                if template_id == "logitech_x52":
                    # The plain X52 has no MFD wheels: those boxes stay empty
                    self.assertTrue(all(f.startswith("mfd_") and "wheel" in f for f in unmapped), unmapped)
                else:
                    self.assertFalse(unmapped, "PDF fields with no mapping")
                buttons = [v for v in mapping["button_mapping"].values() if isinstance(v, int)]
                self.assertEqual(len(buttons), len(set(buttons)), "a button number is used twice")
                self.assertLessEqual(max(buttons), t.button_count)

    def test_plain_x52_and_pro_number_buttons_differently(self):
        x52 = self.mgr.load_field_mapping(self.template("logitech_x52"))["button_mapping"]
        pro = self.mgr.load_field_mapping(self.template("logitech_x52_pro"))["button_mapping"]
        self.assertEqual((x52["btn_i"], pro["btn_i"]), (30, 31))
        self.assertEqual((x52["stick_hat_up"], pro["stick_hat_up"]), (16, 20))
        self.assertEqual(pro["lbl_btn_i"], "[i (clutch) · btn 31]")
        self.assertEqual(x52["lbl_mfd_rwheel_up"], "[X52 Pro only]")

    def _preset_values(self, preset, js):
        """input code -> action names, from one of SC's own presets."""
        values = {}
        for action in ET.parse(os.path.join(PRESETS, preset)).getroot().iter("action"):
            for rebind in action.iter("rebind"):
                code = (rebind.get("input") or "").strip()
                if re.fullmatch(rf"js{js}_\S+", code):
                    values.setdefault(code, action.get("name"))
        return values

    def _populate(self, template_id, preset, js):
        t = self.template(template_id)
        out = os.path.join(self._tmp(), f"{template_id}.pdf")
        self.assertTrue(self.mgr.populate_pdf(t, self._preset_values(preset, js), out))
        doc = pymupdf.open(out)
        filled = {w.field_name: w.field_value for w in doc[0].widgets() if w.field_value}
        doc.close()
        return filled

    def _tmp(self):
        import tempfile
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return d.name

    def test_sc_x52_pro_preset_fills_the_template(self):
        filled = self._populate("logitech_x52_pro", "layout_hotas_x52_pro.xml", 1)
        self.assertEqual(filled["btn_i"], "v_ifcs_toggle_vector_decoupling")  # js1_button31
        self.assertEqual(filled["thr_hat_up"], "v_strafe_up")                 # js1_button24
        self.assertEqual(filled["pov_up"], "v_view_pitch_up")                 # js1_hat1_up
        self.assertEqual(filled["axis_twist"], "v_roll")                      # js1_rotz
        # SC's X52 presets bind the throttle as "throttlez": it must land on the Z box
        self.assertEqual(filled["axis_throttle"], "v_strafe_forward_abs")
        self.assertEqual(filled["lbl_trigger1"], "Trigger · btn 1")

    def test_sc_x56_preset_fills_both_halves(self):
        stick = self._populate("logitech_x56_stick", "layout_hotas_x56.xml", 1)
        self.assertEqual(stick["hat2_right"], "v_strafe_right")  # js1_button12
        self.assertEqual(stick["stick_twist"], "v_roll")
        throttle = self._populate("logitech_x56_throttle", "layout_hotas_x56.xml", 2)
        self.assertEqual(throttle["scroll_up"], "v_view_zoom_in")       # js2_button30
        self.assertEqual(throttle["rot_f_fwd"], "v_speed_range_abs")    # js2_z
        self.assertEqual(throttle["thr_right"], "v_strafe_forward_abs")  # js2_y

    def test_fixture_profiles_resolve_to_templates(self):
        expect = {
            "logitech_x52.xml": ["logitech_x52"],
            "logitech_x52_pro.xml": ["logitech_x52_pro"],
            "logitech_x56.xml": ["logitech_x56_stick", "logitech_x56_throttle"],
        }
        for fixture, ids in expect.items():
            with self.subTest(fixture=fixture):
                profile = ProfileParser(os.path.join(FIXTURES, fixture)).parse()
                sticks = [d for d in profile.devices if d.device_type == "joystick"]
                found = []
                for d in sticks:
                    guid = re.search(r"\{([0-9A-F-]+)\}", d.product_id or "")
                    t = self.mgr.find_template(d.product_name, guid.group(1) if guid else None)
                    found.append(t.id if t else None)
                self.assertEqual(found, ids)


class LogitechDeviceViewTests(unittest.TestCase):
    """The real Device View, offscreen, on the fixture profiles."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError as e:  # no Qt GUI libraries on this machine
            raise unittest.SkipTest(f"PyQt6 GUI unavailable: {e}")
        cls.app = QApplication.instance() or QApplication([])

    def entries(self, fixture):
        from gui.qtpdf_device_widget import QtPdfDeviceWidget
        w = QtPdfDeviceWidget(TEMPLATES)
        w.load_profile(ProfileParser(os.path.join(FIXTURES, fixture)).parse())
        return w, [data[2] for _, data in w._profile_device_entries()]

    def test_device_view_lists_one_page_per_part(self):
        # The X56 names contain "Rhino", which once read as a right-hand stick
        # and hid both templates; an X52 Pro must not also list the plain X52.
        self.assertEqual(self.entries("logitech_x56.xml")[1],
                         ["Logitech/Saitek X56 Stick", "Logitech/Saitek X56 Throttle"])
        self.assertEqual(self.entries("logitech_x52_pro.xml")[1], ["Logitech/Saitek X52 Pro"])
        self.assertEqual(self.entries("logitech_x52.xml")[1], ["Logitech/Saitek X52"])

    def test_export_all_devices_fills_both_x56_pages(self):
        import tempfile
        from unittest import mock
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        w, _ = self.entries("logitech_x56.xml")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "x56.pdf")
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(out, "")), \
                 mock.patch.object(QMessageBox, "information"), \
                 mock.patch.object(QMessageBox, "critical") as crit:
                w.export_all_devices()
            crit.assert_not_called()
            doc = pymupdf.open(out)
            titles = [entry[1] for entry in doc.get_toc()]
            texts = [page.get_text() for page in doc]
            doc.close()
        self.assertEqual(len(titles), 2)
        self.assertTrue(titles[0].startswith("Logitech/Saitek X56 Stick · js1"))
        self.assertTrue(titles[1].startswith("Logitech/Saitek X56 Throttle · js2"))
        # Labels come from the label system, so match loosely on each page's own inputs
        self.assertNotEqual(texts[0].strip(), "")
        self.assertNotEqual(texts[1].strip(), "")

    def test_x52_throttle_box_edits_the_throttlez_binding(self):
        # SC's X52 presets bind the throttle as js1_throttlez. The Z box must
        # show, click and edit that binding, not open an empty js1_z.
        w, _ = self.entries("logitech_x52.xml")
        _, (w.current_device, w.current_device_instance, w.current_template_search_name) = \
            w._profile_device_entries()[0]
        w.load_device_pdf()
        mapping = w.pdf_manager.load_field_mapping(w.current_template)
        self.assertEqual(w.map_pdf_field_to_input_code("axis_throttle", mapping), "js1_throttlez")
        self.assertTrue(w.current_field_values.get("js1_throttlez"))  # the box has a label
        self.assertEqual(w.field_to_input_code.get("axis_throttle"), "js1_throttlez")  # click target
        # A profile that binds plain js1_z keeps using js1_z
        for b in w.current_profile.get_all_bindings():
            if b.input_code.strip() == "js1_throttlez":
                b.input_code = "js1_z"
        self.assertEqual(w.map_pdf_field_to_input_code("axis_throttle", mapping), "js1_z")

    def test_device_side(self):
        from gui.qtpdf_device_widget import device_side
        self.assertEqual(device_side("VKBsim Gladiator EVO R"), (False, True))
        self.assertEqual(device_side("VKBsim Gladiator EVO OT L SEM"), (True, False))
        self.assertEqual(device_side("LEFT VPC Stick MT-50CM3"), (True, False))
        self.assertEqual(device_side("Saitek Pro Flight X-56 Rhino Stick"), (False, False))
        self.assertEqual(device_side("Logitech X56 H.O.T.A.S. Throttle"), (False, False))


if __name__ == "__main__":
    unittest.main()
