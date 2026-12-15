"""Tests for Export All Devices: the multi-page device PDF builder and the
Device View code that picks one page per profile device."""
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

import pymupdf

from exporters.device_pages_exporter import (
    DevicePage, build_device_pages_pdf, choose_template_variants, TITLE_STRIP_HEIGHT)

EXAMPLES = os.path.join(ROOT, "example-profiles")


def make_form_pdf(path, value):
    """A one-page PDF with a js1_button1 text field holding `value`."""
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=300)
    w = pymupdf.Widget()
    w.field_name = "js1_button1"
    w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
    w.rect = pymupdf.Rect(50, 50, 350, 80)
    w.field_value = value
    page.add_widget(w)
    doc.save(path)
    doc.close()


class TestBuildDevicePagesPdf(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_pages_titles_bookmarks_and_flattened_fields(self):
        a, b = os.path.join(self.dir, "a.pdf"), os.path.join(self.dir, "b.pdf")
        # Same field name on both pages, different values: merged unflattened
        # forms would show one value on both pages.
        make_form_pdf(a, "Fire Group 1")
        make_form_pdf(b, "Target Cycle")
        out = os.path.join(self.dir, "out.pdf")

        count = build_device_pages_pdf(
            [DevicePage("Stick L · js1", a), DevicePage("Stick R · js2", b)], out)

        self.assertEqual(count, 2)
        doc = pymupdf.open(out)
        self.assertEqual(doc.page_count, 2)
        self.assertEqual(doc.get_toc(), [[1, "Stick L · js1", 1], [1, "Stick R · js2", 2]])
        texts = [p.get_text() for p in doc]
        self.assertIn("Fire Group 1", texts[0])
        self.assertNotIn("Target Cycle", texts[0])
        self.assertIn("Target Cycle", texts[1])
        self.assertIn("Stick L · js1", texts[0])
        for p in doc:
            self.assertEqual(list(p.widgets()), [])
            self.assertEqual(p.rect.height, 300 + TITLE_STRIP_HEIGHT)
        doc.close()

    def test_nothing_to_export_raises(self):
        with self.assertRaises(ValueError):
            build_device_pages_pdf([], os.path.join(self.dir, "x.pdf"))


def t(name):
    return SimpleNamespace(name=name)


class TestChooseTemplateVariants(unittest.TestCase):

    def names(self, templates, omni):
        return [x.name for x in choose_template_variants(templates, omni)]

    def test_standard_and_ota_same_side_follow_omni_toggle(self):
        ts = [t("VKB Gladiator SCG (Left)"), t("VKB Gladiator SCG OTA (Left)")]
        self.assertEqual(self.names(ts, False), ["VKB Gladiator SCG (Left)"])
        self.assertEqual(self.names(ts, True), ["VKB Gladiator SCG OTA (Left)"])

    def test_single_kind_kept_either_way(self):
        ts = [t("VKB SEM"), t("VKB Gunfighter SCG OTA (Right)")]
        self.assertEqual(self.names(ts, False), ["VKB SEM", "VKB Gunfighter SCG OTA (Right)"])
        self.assertEqual(self.names(ts, True), ["VKB SEM", "VKB Gunfighter SCG OTA (Right)"])

    def test_ota_is_a_word_not_a_substring(self):
        # ROTARY / TOTAL hold the letters OTA but are not OTA templates.
        ts = [t("Acme Rotary (Left)"), t("Acme Rotary OTA (Left)")]
        self.assertEqual(self.names(ts, False), ["Acme Rotary (Left)"])
        self.assertEqual(self.names(ts, True), ["Acme Rotary OTA (Left)"])

    def test_sides_are_independent(self):
        ts = [t("VKB Gladiator SCG (Left)"), t("VKB Gladiator SCG OTA (Right)")]
        self.assertEqual(self.names(ts, False), [x.name for x in ts])


class TestExportAllDevicesWidget(unittest.TestCase):
    """Runs the real Device View export on an example profile, offscreen."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError as e:  # no Qt GUI libraries on this machine
            raise unittest.SkipTest(f"PyQt6 GUI unavailable: {e}")
        cls.app = QApplication.instance() or QApplication([])

        from parser.xml_parser import ProfileParser
        from gui.qtpdf_device_widget import QtPdfDeviceWidget
        profile = ProfileParser(os.path.join(
            EXAMPLES, "layout_osiris-vkb-2025-10-25_exported.xml")).parse()
        cls.widget = QtPdfDeviceWidget(os.path.join(ROOT, "visual-templates"))
        cls.widget.load_profile(profile)

    def test_one_page_per_physical_part_with_nothing_connected(self):
        # EVO R plus EVO L+SEM in the profile, no sticks connected.
        templates = [data[2] for _, data in self.widget._profile_device_entries()]
        self.assertEqual(templates, ["VKB Gladiator SCG (Right)",
                                     "VKB Gladiator SCG (Left)", "VKB SEM"])

    def test_export_writes_titled_pdf_and_restores_view_state(self):
        from unittest import mock
        from PyQt6.QtWidgets import QFileDialog, QMessageBox

        w = self.widget
        before = (w.current_device, w.current_template_search_name)
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "devices")  # no extension: .pdf gets added
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(out, "")), \
                 mock.patch.object(QMessageBox, "information") as info, \
                 mock.patch.object(QMessageBox, "critical") as crit:
                w.export_all_devices()
            crit.assert_not_called()
            info.assert_called_once()
            doc = pymupdf.open(out + ".pdf")
            self.assertEqual(doc.page_count, 3)
            titles = [entry[1] for entry in doc.get_toc()]
            self.assertTrue(titles[0].startswith("VKB Gladiator SCG (Right) · js"))
            doc.close()
        self.assertEqual((w.current_device, w.current_template_search_name), before)

    def test_twin_sticks_each_get_their_own_slot(self):
        # Two sticks of one model: each page must carry its own jsN and labels.
        import copy
        from unittest import mock
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        from gui.qtpdf_device_widget import QtPdfDeviceWidget

        profile = copy.deepcopy(self.widget.current_profile)
        sticks = sorted((d for d in profile.devices if d.device_type == 'joystick'),
                        key=lambda d: d.instance)
        self.assertGreaterEqual(len(sticks), 2)
        for d in sticks:
            d.product_name = sticks[0].product_name
        w = QtPdfDeviceWidget(os.path.join(ROOT, "visual-templates"))
        w.load_profile(profile)
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "twins.pdf")
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(out, "")), \
                 mock.patch.object(QMessageBox, "information"), \
                 mock.patch.object(QMessageBox, "critical") as crit:
                w.export_all_devices()
            crit.assert_not_called()
            doc = pymupdf.open(out)
            titles = [entry[1] for entry in doc.get_toc()]
            texts = [page.get_text() for page in doc]
            doc.close()
        slots = [title.rsplit("· ", 1)[-1] for title in titles]
        self.assertEqual(len(set(slots)), len(slots), titles)
        self.assertEqual(slots[:2], [f"js{sticks[0].instance}", f"js{sticks[1].instance}"])
        self.assertNotEqual(texts[0], texts[1])


if __name__ == "__main__":
    unittest.main()
