"""
Export every device diagram into one multi-page PDF.

Each page is a filled device template (the same PDF that Device View's
Export Graphic writes), flattened so its form fields become plain page
content, with a title strip on top naming the device and its jsN slot.
The result has a bookmark per device, so a tablet or desktop PDF reader
can swipe or arrow-key between devices and jump to one by name.

Pure PyMuPDF; no Qt, so it can be unit-tested headless.
"""

import logging
import re
from dataclasses import dataclass
from typing import Iterable, List

import pymupdf

logger = logging.getLogger(__name__)

# Height of the title strip added above each diagram, in PDF points.
TITLE_STRIP_HEIGHT = 36
TITLE_FONT_SIZE = 16
TITLE_MARGIN = 14


@dataclass
class DevicePage:
    """One page of the export: a title and a filled template PDF on disk."""
    title: str
    pdf_path: str


def build_device_pages_pdf(pages: Iterable[DevicePage], output_path: str) -> int:
    """Merge filled device PDFs into one titled, bookmarked, flattened PDF.

    Only the first page of each source PDF is used (device templates are
    single-page). Returns the number of pages written. Raises ValueError
    when there is nothing to export.
    """
    pages = list(pages)
    if not pages:
        raise ValueError("No device pages to export")

    out = pymupdf.open()
    toc = []
    for page_info in pages:
        src = pymupdf.open(page_info.pdf_path)
        try:
            # Flatten form fields into page content. Every template reuses
            # field names like js1_button1, so unflattened pages would share
            # one value per name once merged into a single document.
            src.bake(annots=True, widgets=True)
            src_rect = src[0].rect

            page = out.new_page(width=src_rect.width,
                                height=src_rect.height + TITLE_STRIP_HEIGHT)
            page.show_pdf_page(
                pymupdf.Rect(0, TITLE_STRIP_HEIGHT, src_rect.width,
                             src_rect.height + TITLE_STRIP_HEIGHT),
                src, 0)
        finally:
            src.close()

        page.draw_rect(pymupdf.Rect(0, 0, page.rect.width, TITLE_STRIP_HEIGHT),
                       color=None, fill=(0.051, 0.094, 0.149))  # #0D1826 app navy
        page.insert_text(
            (TITLE_MARGIN, TITLE_STRIP_HEIGHT / 2 + TITLE_FONT_SIZE * 0.35),
            page_info.title, fontsize=TITLE_FONT_SIZE, fontname="helv",
            color=(0.847, 0.910, 0.941))  # #D8E8F0
        toc.append([1, page_info.title, out.page_count])

    out.set_toc(toc)
    out.set_metadata({"title": "Star Citizen device mappings",
                      "creator": "SC Profile Editor"})
    # Open in single-page mode with the bookmarks visible where supported.
    try:
        out.set_pagelayout("SinglePage")
        out.set_pagemode("UseOutlines")
    except Exception:  # older PyMuPDF; cosmetic only
        pass
    out.save(output_path, garbage=3, deflate=True)
    count = out.page_count
    out.close()
    logger.info(f"Exported {count} device page(s) to {output_path}")
    return count


_OTA_RE = re.compile(r'\bOTA\b', re.IGNORECASE)


def _is_ota(name: str) -> bool:
    """True for an Omni Throttle Adapter template (OTA as a word, not 'ROTARY')."""
    return bool(_OTA_RE.search(name))


def choose_template_variants(templates: List, omni: bool) -> List:
    """Pick which matching templates of one device get a page.

    A device can match both a standard and an OTA (Omni Throttle Adapter)
    variant of the same side. Device View's dropdown lists both and lets
    the user choose; the export should hold one page per physical part,
    so the Omni toggle decides: OTA variants when on, standard when off.
    A side with only one kind of variant keeps it either way.
    """
    def key(t):
        base = re.sub(r'\s+OTA\b', '', t.name, flags=re.IGNORECASE)
        return ' '.join(base.upper().split())

    groups = {}
    for t in templates:
        groups.setdefault(key(t), []).append(t)

    chosen = []
    for t in templates:
        group = groups[key(t)]
        is_ota = _is_ota(t.name)
        has_other_kind = any(_is_ota(g.name) != is_ota for g in group)
        if not has_other_kind or is_ota == omni:
            chosen.append(t)
    return chosen
