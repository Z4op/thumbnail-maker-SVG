"""
Episode Cover Generator - GUI (PyQt6)

Generates episode cover images from an SVG template (replacing the text
of the element with id="ep_number") and converts each one to PNG.

Requirements:
    pip install PyQt6 cairosvg
"""

import sys
from pathlib import Path
import xml.etree.ElementTree as ET

from PyQt6.QtCore import Qt, QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QLineEdit, QPushButton,
    QSpinBox, QFileDialog, QMessageBox, QGridLayout, QHBoxLayout,
    QVBoxLayout, QProgressBar, QPlainTextEdit, QGroupBox,
)

try:
    import cairosvg
    CAIROSVG_OK = True
except ImportError:
    CAIROSVG_OK = False


class CoverWorker(QObject):
    """Background worker that generates the covers off the UI thread."""
    log = pyqtSignal(str)
    progress = pyqtSignal(int)
    finished = pyqtSignal()

    def __init__(self, template, svg_folder, png_folder,
                 start_ep, end_ep, prefix):
        super().__init__()
        self.template = template
        self.svg_folder = svg_folder
        self.png_folder = png_folder
        self.start_ep = start_ep
        self.end_ep = end_ep
        self.prefix = prefix
        self.stop_requested = False

    def stop(self):
        self.stop_requested = True

    def run(self):
        try:
            # Register the standard SVG namespace
            ET.register_namespace("", "http://www.w3.org/2000/svg")

            svg_dir = Path(self.svg_folder)
            png_dir = Path(self.png_folder)
            svg_dir.mkdir(parents=True, exist_ok=True)
            png_dir.mkdir(parents=True, exist_ok=True)

            for ep in range(self.start_ep, self.end_ep + 1):
                if self.stop_requested:
                    self.log.emit("Stopped by user.")
                    return

                try:
                    tree = ET.parse(self.template)
                    root = tree.getroot()
                except (ET.ParseError, OSError) as err:
                    self.log.emit(f"ERROR: invalid SVG template: {err}")
                    return

                # Find the element with id="ep_number"
                target = root.find(".//*[@id='ep_number']")
                if target is None:
                    self.log.emit("ERROR: id='ep_number' not found in the "
                                  "template. Check the file and retry.")
                    return
                target.text = f"{self.prefix}{ep}"

                # 1. Save the generated SVG
                svg_file = svg_dir / f"episode_{ep:02d}.svg"
                tree.write(svg_file, encoding="utf-8", xml_declaration=True)

                # 2. Convert the SVG to PNG
                png_file = png_dir / f"episode_{ep:02d}.png"
                cairosvg.svg2png(url=str(svg_file), write_to=str(png_file))

                self.log.emit(f"Created SVG and PNG for episode {ep}")
                self.progress.emit(1)

            self.log.emit(f"Done! Generated {self.end_ep - self.start_ep + 1} "
                          f"covers.")
        except Exception as err:  # unexpected errors (folders, permissions...)
            self.log.emit(f"Unexpected ERROR: {err}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Episode Cover Generator")
        self.resize(680, 540)
        self.setMinimumSize(600, 500)

        self.thread = None
        self.worker = None

        self._build_ui()

        if not CAIROSVG_OK:
            self.log_msg("WARNING: the 'cairosvg' module is not installed. "
                         "Run: pip install cairosvg")

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)

        # --- Paths ---
        grid = QGridLayout()
        grid.addWidget(QLabel("SVG template file:"), 0, 0)
        self.in_template = QLineEdit()
        grid.addWidget(self.in_template, 1, 0)
        btn_template = QPushButton("Browse...")
        btn_template.clicked.connect(self._pick_template)
        grid.addWidget(btn_template, 1, 1)

        grid.addWidget(QLabel("SVG output folder:"), 2, 0)
        self.in_svg = QLineEdit("output_svg")
        grid.addWidget(self.in_svg, 3, 0)
        btn_svg = QPushButton("Browse...")
        btn_svg.clicked.connect(lambda: self._pick_folder(self.in_svg))
        grid.addWidget(btn_svg, 3, 1)

        grid.addWidget(QLabel("PNG output folder:"), 4, 0)
        self.in_png = QLineEdit("covers")
        grid.addWidget(self.in_png, 5, 0)
        btn_png = QPushButton("Browse...")
        btn_png.clicked.connect(lambda: self._pick_folder(self.in_png))
        grid.addWidget(btn_png, 5, 1)

        grid.setColumnStretch(0, 1)
        layout.addLayout(grid)

        # --- Episodes ---
        box = QGroupBox("Episodes")
        row = QHBoxLayout(box)
        row.addWidget(QLabel("From episode:"))
        self.spin_start = QSpinBox()
        self.spin_start.setRange(0, 999999)
        self.spin_start.setValue(1)
        row.addWidget(self.spin_start)
        row.addSpacing(16)
        row.addWidget(QLabel("To episode:"))
        self.spin_end = QSpinBox()
        self.spin_end.setRange(0, 999999)
        self.spin_end.setValue(10)
        row.addWidget(self.spin_end)
        row.addSpacing(16)
        row.addWidget(QLabel("Prefix:"))
        self.in_prefix = QLineEdit("Episode ")
        self.in_prefix.setMaximumWidth(140)
        row.addWidget(self.in_prefix)
        row.addStretch(1)
        layout.addWidget(box)

        # --- Buttons ---
        btn_row = QHBoxLayout()
        self.btn_start = QPushButton("Generate covers")
        self.btn_start.clicked.connect(self._start)
        btn_row.addWidget(self.btn_start)
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop)
        btn_row.addWidget(self.btn_stop)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        # --- Progress ---
        self.progress = QProgressBar()
        layout.addWidget(self.progress)

        # --- Log ---
        layout.addWidget(QLabel("Log:"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        layout.addWidget(self.txt_log, stretch=1)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _pick_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose the SVG template", "",
            "SVG files (*.svg);;All files (*)")
        if path:
            self.in_template.setText(path)

    def _pick_folder(self, field):
        path = QFileDialog.getExistingDirectory(self, "Choose a folder")
        if path:
            field.setText(path)

    def _start(self):
        if not CAIROSVG_OK:
            QMessageBox.critical(
                self, "Missing dependency",
                "The 'cairosvg' module is not installed.\n"
                "Install it with:\n\npip install cairosvg")
            return

        template = self.in_template.text().strip()
        if not template:
            QMessageBox.warning(self, "Missing data",
                                "Please select the SVG template file.")
            return
        if not Path(template).is_file():
            QMessageBox.critical(self, "File not found",
                                 f"The file does not exist:\n{template}")
            return
        if self.spin_end.value() < self.spin_start.value():
            QMessageBox.warning(
                self, "Error",
                "The last episode must be greater than or equal to the "
                "first one.")
            return

        self.worker = CoverWorker(
            template, self.in_svg.text(), self.in_png.text(),
            self.spin_start.value(), self.spin_end.value(),
            self.in_prefix.text())
        self.worker.log.connect(self.log_msg)
        self.worker.progress.connect(self.progress.value)
        self.worker.finished.connect(self._finished)

        self.thread = QThread(self)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress.setRange(0, self.spin_end.value()
                               - self.spin_start.value() + 1)
        self.progress.setValue(0)

        self.thread.start()

    def _stop(self):
        if self.worker is not None:
            self.worker.stop()

    def _finished(self):
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        if self.thread is not None:
            self.thread.wait(2000)
            self.thread = None
            self.worker = None

    def log_msg(self, message):
        self.txt_log.appendPlainText(message)

    def closeEvent(self, event):
        if self.thread is not None and self.thread.isRunning():
            self.worker.stop()
            self.thread.quit()
            if not self.thread.wait(3000):
                event.ignore()
                QMessageBox.warning(
                    self, "Work in progress",
                    "Please wait for the job to finish and try again.")
                return
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
