"""Update-available dialog with scrollable release notes.

Ported from Smart Citizen's ``src/gui/update_dialog.py``. The caller renders
the release notes markdown to HTML (``MainWindow.markdown_to_html`` supplies
the palette colors), so this module stays free of theme logic.

The user's decision is in ``.choice`` after ``exec()``:

- ``CHOICE_UPDATE``    download and run the installer, then restart.
- ``CHOICE_OPEN_PAGE`` open the GitHub release page in the browser.
- ``CHOICE_LATER``     dismissed.

``can_auto_update=False`` (running from source, or a release with no
installer asset) swaps Update Now for Open Release Page, so the install path
is never offered where it can't work.
"""
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)


class UpdateDialog(QDialog):
    CHOICE_UPDATE = "update"
    CHOICE_OPEN_PAGE = "open_page"
    CHOICE_LATER = "later"

    def __init__(self, parent, latest: str, current: str, notes_html: str,
                 can_auto_update: bool):
        super().__init__(parent)
        self.choice = self.CHOICE_LATER

        self.setWindowTitle("Update Available")
        self.setModal(True)
        self.resize(560, 480)

        layout = QVBoxLayout(self)

        headline = QLabel(
            f"<b>SC Profile Editor v{latest}</b> is available. "
            f"You have v{current}."
        )
        headline.setWordWrap(True)
        layout.addWidget(headline)

        self.notes = QTextBrowser(self)
        self.notes.setHtml(notes_html or "<p><i>No release notes.</i></p>")
        self.notes.setOpenExternalLinks(True)
        layout.addWidget(self.notes, stretch=1)

        if can_auto_update:
            note = QLabel(
                "Update Now downloads the installer, closes SC Profile Editor, "
                "installs the update and reopens the app. Your settings and "
                "label overrides are kept."
            )
            note.setWordWrap(True)
            note.setProperty("role", "secondary")
            layout.addWidget(note)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        if can_auto_update:
            self.primary_button = QPushButton("Update Now")
            self.primary_button.clicked.connect(self._choose_update)
        else:
            self.primary_button = QPushButton("Open Release Page")
            self.primary_button.clicked.connect(self._choose_open_page)
        self.primary_button.setDefault(True)
        self.later_button = QPushButton("Later")
        self.later_button.clicked.connect(self.reject)
        buttons.addWidget(self.primary_button)
        buttons.addWidget(self.later_button)
        layout.addLayout(buttons)

    def _choose_update(self) -> None:
        self.choice = self.CHOICE_UPDATE
        self.accept()

    def _choose_open_page(self) -> None:
        self.choice = self.CHOICE_OPEN_PAGE
        self.accept()
