"""Tests for keeping the main window on a 1920x1080 screen."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from utils.window_fit import fit_rect_to_screen  # noqa: E402

# 1920x1080 with a 40 px taskbar at the bottom.
HD = (0, 0, 1920, 1040)


def test_window_that_fits_is_unchanged():
    assert fit_rect_to_screen((100, 100, 1200, 800), HD) == (100, 100, 1200, 800)


def test_too_tall_window_is_shrunk_and_moved_up():
    assert fit_rect_to_screen((100, 100, 1600, 1240), HD) == (100, 0, 1600, 1040)


def test_window_past_bottom_right_slides_back():
    assert fit_rect_to_screen((1500, 900, 1200, 800), HD) == (720, 240, 1200, 800)


def test_window_above_screen_is_pulled_down():
    assert fit_rect_to_screen((-50, -30, 1200, 800), HD) == (0, 0, 1200, 800)


def test_second_monitor_offset_is_respected():
    right = (1920, 0, 1920, 1040)
    assert fit_rect_to_screen((100, 100, 1200, 800), right) == (1920, 100, 1200, 800)


def test_too_wide_window_is_capped():
    assert fit_rect_to_screen((0, 0, 2560, 900), HD) == (0, 0, 1920, 900)
