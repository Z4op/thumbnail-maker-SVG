"""
Generatore Copertine - GUI (PyQt6)

Versione PyQt6 dello script che genera le copertine degli episodi
a partire da un template SVG e le converte in PNG.

Requisiti:
    pip install PyQt6 cairosvg
oppure su CachyOS/Arch:
    sudo pacman -S python-pyqt6
    pip install cairosvg
"""

import sys
from pathlib import Path
import xml.etree.ElementTree as ET

from PyQt6.QtCore import Qt, QObject, pyqtSignal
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


class Lavoro(QObject):
    """Elaborazione eseguita in un thread separato."""
    log = pyqtSignal(str)
    progresso = pyqtSignal(int)
    finito = pyqtSignal()

    def __init__(self, template, cartella_svg, cartella_png,
                 start_ep, end_ep, prefisso):
        super().__init__()
        self.template = template
        self.cartella_svg = cartella_svg
        self.cartella_png = cartella_png
        self.start_ep = start_ep
        self.end_ep = end_ep
        self.prefisso = prefisso
        self.ferma_richiesta = False

    def ferma(self):
        self.ferma_richiesta = True

    def run(self):
        try:
            ET.register_namespace("", "http://www.w3.org/2000/svg")

            path_svg = Path(self.cartella_svg)
            path_png = Path(self.cartella_png)
            path_svg.mkdir(parents=True, exist_ok=True)
            path_png.mkdir(parents=True, exist_ok=True)

            for ep in range(self.start_ep, self.end_ep + 1):
                if self.ferma_richiesta:
                    self.log.emit("Elaborazione interrotta dall'utente.")
                    return

                try:
                    tree = ET.parse(self.template)
                    root = tree.getroot()
                except (ET.ParseError, OSError) as err:
                    self.log.emit(f"ERRORE: template SVG non valido: {err}")
                    return

                target = root.find(".//*[@id='ep_number']")
                if target is None:
                    self.log.emit("ERRORE: id='ep_number' non trovato nel "
                                  "template. Controlla il file e riprova.")
                    return
                target.text = f"{self.prefisso}{ep}"

                file_svg = path_svg / f"episode_{ep:02d}.svg"
                tree.write(file_svg, encoding="utf-8", xml_declaration=True)

                file_png = path_png / f"episode_{ep:02d}.png"
                cairosvg.svg2png(url=str(file_svg), write_to=str(file_png))

                self.log.emit(f"Creati SVG e PNG per l'episodio {ep}")
                self.progresso.emit(1)

            self.log.emit(f"Fatto! Generati "
                          f"{self.end_ep - self.start_ep + 1} episodi.")
        except Exception as err:  # errori imprevisti (cartelle, permessi...)
            self.log.emit(f"ERRORE imprevisto: {err}")
        finally:
            self.finito.emit()


class Finestra(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Generatore Copertine Episode")
        self.resize(680, 540)
        self.setMinimumSize(600, 500)

        self.thread = None
        self.lavoro = None

        self._costruisci_interfaccia()

        if not CAIROSVG_OK:
            self.log_msg("ATTENZIONE: modulo 'cairosvg' non installato. "
                         "Esegui: pip install cairosvg")

    # ------------------------------------------------------------------
    # Interfaccia
    # ------------------------------------------------------------------
    def _costruisci_interfaccia(self):
        centrale = QWidget()
        self.setCentralWidget(centrale)
        layout = QVBoxLayout(centrale)
        layout.setSpacing(10)

        # --- Percorsi ---
        griglia = QGridLayout()
        griglia.addWidget(QLabel("File template SVG:"), 0, 0)
        self.in_template = QLineEdit()
        griglia.addWidget(self.in_template, 1, 0)
        btn_template = QPushButton("Sfoglia...")
        btn_template.clicked.connect(self._scegli_template)
        griglia.addWidget(btn_template, 1, 1)

        griglia.addWidget(QLabel("Cartella di output SVG:"), 2, 0)
        self.in_svg = QLineEdit("output_svg")
        griglia.addWidget(self.in_svg, 3, 0)
        btn_svg = QPushButton("Sfoglia...")
        btn_svg.clicked.connect(lambda: self._scegli_cartella(self.in_svg))
        griglia.addWidget(btn_svg, 3, 1)

        griglia.addWidget(QLabel("Cartella di output PNG:"), 4, 0)
        self.in_png = QLineEdit("copertine")
        griglia.addWidget(self.in_png, 5, 0)
        btn_png = QPushButton("Sfoglia...")
        btn_png.clicked.connect(lambda: self._scegli_cartella(self.in_png))
        griglia.addWidget(btn_png, 5, 1)

        griglia.setColumnStretch(0, 1)
        layout.addLayout(griglia)

        # --- Episodi ---
        box = QGroupBox("Episodi")
        riga = QHBoxLayout(box)
        riga.addWidget(QLabel("Da episodio:"))
        self.spin_start = QSpinBox()
        self.spin_start.setRange(0, 999999)
        self.spin_start.setValue(1)
        riga.addWidget(self.spin_start)
        riga.addSpacing(16)
        riga.addWidget(QLabel("A episodio:"))
        self.spin_end = QSpinBox()
        self.spin_end.setRange(0, 999999)
        self.spin_end.setValue(10)
        riga.addWidget(self.spin_end)
        riga.addSpacing(16)
        riga.addWidget(QLabel("Prefisso:"))
        self.in_prefisso = QLineEdit("Episode ")
        self.in_prefisso.setMaximumWidth(140)
        riga.addWidget(self.in_prefisso)
        riga.addStretch(1)
        layout.addWidget(box)

        # --- Pulsanti ---
        riga_btn = QHBoxLayout()
        self.btn_avvia = QPushButton("Genera copertine")
        self.btn_avvia.clicked.connect(self._avvia)
        riga_btn.addWidget(self.btn_avvia)
        self.btn_ferma = QPushButton("Ferma")
        self.btn_ferma.setEnabled(False)
        self.btn_ferma.clicked.connect(self._ferma)
        riga_btn.addWidget(self.btn_ferma)
        riga_btn.addStretch(1)
        layout.addLayout(riga_btn)

        # --- Avanzamento ---
        self.progresso = QProgressBar()
        layout.addWidget(self.progresso)

        # --- Log ---
        layout.addWidget(QLabel("Log:"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        layout.addWidget(self.txt_log, stretch=1)

    # ------------------------------------------------------------------
    # Azioni
    # ------------------------------------------------------------------
    def _scegli_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Scegli il template SVG", "",
            "File SVG (*.svg);;Tutti i file (*)")
        if path:
            self.in_template.setText(path)

    def _scegli_cartella(self, campo):
        path = QFileDialog.getExistingDirectory(self, "Scegli la cartella")
        if path:
            campo.setText(path)

    def _avvia(self):
        if not CAIROSVG_OK:
            QMessageBox.critical(
                self, "Dipendenza mancante",
                "Il modulo 'cairosvg' non è installato.\n"
                "Installalo con:\n\npip install cairosvg")
            return

        template = self.in_template.text().strip()
        if not template:
            QMessageBox.warning(self, "Dati mancanti",
                                "Seleziona il file template SVG.")
            return
        if not Path(template).is_file():
            QMessageBox.critical(self, "File non trovato",
                                 f"Il file non esiste:\n{template}")
            return
        if self.spin_end.value() < self.spin_start.value():
            QMessageBox.warning(
                self, "Errore",
                "L'episodio finale deve essere maggiore o uguale a quello "
                "iniziale.")
            return

        self.lavoro = Lavoro(
            template, self.in_svg.text(), self.in_png.text(),
            self.spin_start.value(), self.spin_end.value(),
            self.in_prefisso.text())
        self.lavoro.log.connect(self.log_msg)
        self.lavoro.progresso.connect(self.progresso.value)
        self.lavoro.finito.connect(self._finito)

        from PyQt6.QtCore import QThread
        self.thread = QThread(self)
        self.lavoro.moveToThread(self.thread)
        self.thread.started.connect(self.lavoro.run)
        self.lavoro.finito.connect(self.thread.quit)

        self.btn_avvia.setEnabled(False)
        self.btn_ferma.setEnabled(True)
        self.progresso.setRange(0, self.spin_end.value()
                                - self.spin_start.value() + 1)
        self.progresso.setValue(0)

        self.thread.start()

    def _ferma(self):
        if self.lavoro is not None:
            self.lavoro.ferma()

    def _finito(self):
        self.btn_avvia.setEnabled(True)
        self.btn_ferma.setEnabled(False)
        if self.thread is not None:
            self.thread.wait(2000)
            self.thread = None
            self.lavoro = None

    def log_msg(self, messaggio):
        self.txt_log.appendPlainText(messaggio)

    def closeEvent(self, evento):
        if self.thread is not None and self.thread.isRunning():
            self.lavoro.ferma()
            self.thread.quit()
            if not self.thread.wait(3000):
                evento.ignore()
                QMessageBox.warning(
                    self, "Elaborazione in corso",
                    "Attendi il termine o riprova tra qualche istante.")
                return
        evento.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    finestra = Finestra()
    finestra.show()
    sys.exit(app.exec())
