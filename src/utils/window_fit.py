"""Pure geometry helper that keeps the main window on screen.

Kept free of Qt so it can be unit tested without a display.
"""


def fit_rect_to_screen(rect, screen):
    """Shrink and move ``rect`` so it lies wholly inside ``screen``.

    Both arguments are ``(x, y, width, height)`` tuples: ``rect`` is the
    window's outer frame and ``screen`` the screen's available area (the
    desktop minus the taskbar). The size is capped at the screen's size, then
    the rect is slid back inside so the title bar and every edge can be
    reached. Returns the new ``(x, y, width, height)``.
    """
    x, y, w, h = rect
    sx, sy, sw, sh = screen
    w = min(w, sw)
    h = min(h, sh)
    x = min(max(x, sx), sx + sw - w)
    y = min(max(y, sy), sy + sh - h)
    return (x, y, w, h)
