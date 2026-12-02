"""
Generatore Copertine - GUI (tkinter)

Versione con interfaccia grafica dello script che genera le copertine
degli episodi a partire da un template SVG e le converte in PNG.

Requisiti:
    pip install cairosvg
(tkinter e' incluso di serie con Python su Windows e macOS;
 su Linux: sudo apt install python3-tk)
"""

from pathlib import Path
import threading
import queue
import xml.etree.ElementTree as ET

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import cairosvg
    CAIROSVG_OK = True
except ImportError:
    CAIROSVG_OK = False


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Generatore Copertine Episode")
        self.geometry("640x520")
        self.minsize(560, 480)

        self.log_queue = queue.Queue()
        self.lavoro_attivo = False

        self._costruisci_interfaccia()
        self.after(100, self._svuota_log_queue)

        if not CAIROSVG_OK:
            self._log("ATTENZIONE: modulo 'cairosvg' non installato. "
                      "Esegui: pip install cairosvg")

    # ------------------------------------------------------------------
    # Interfaccia
    # ------------------------------------------------------------------
    def _costruisci_interfaccia(self):
        pad = {"padx": 10, "pady": 6}
        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, **pad)

        # --- Template ---
        ttk.Label(main, text="File template SVG:").grid(
            row=0, column=0, sticky="w")
        self.var_template = tk.StringVar()
        ttk.Entry(main, textvariable=self.var_template).grid(
            row=1, column=0, sticky="ew")
        ttk.Button(main, text="Sfoglia...",
                   command=self._scegli_template).grid(
            row=1, column=1, padx=(6, 0))

        # --- Cartella SVG ---
        ttk.Label(main, text="Cartella di output SVG:").grid(
            row=2, column=0, sticky="w", pady=(12, 0))
        self.var_cartella_svg = tk.StringVar(value="output_svg")
        ttk.Entry(main, textvariable=self.var_cartella_svg).grid(
            row=3, column=0, sticky="ew")
        ttk.Button(main, text="Sfoglia...",
                   command=lambda: self._scegli_cartella(
                       self.var_cartella_svg)).grid(
            row=3, column=1, padx=(6, 0), pady=(12, 0))

        # --- Cartella PNG ---
        ttk.Label(main, text="Cartella di output PNG:").grid(
            row=4, column=0, sticky="w", pady=(12, 0))
        self.var_cartella_png = tk.StringVar(value="copertine")
        ttk.Entry(main, textvariable=self.var_cartella_png).grid(
            row=5, column=0, sticky="ew")
        ttk.Button(main, text="Sfoglia...",
                   command=lambda: self._scegli_cartella(
                       self.var_cartella_png)).grid(
            row=5, column=1, padx=(6, 0), pady=(12, 0))

        # --- Parametri episodi ---
        params = ttk.LabelFrame(main, text="Episodi", padding=10)
        params.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(16, 0))

        ttk.Label(params, text="Da episodio:").grid(row=0, column=0,
                                                    sticky="w")
        self.var_start = tk.StringVar(value="1")
        ttk.Spinbox(params, from_=0, to=99999, width=8,
                    textvariable=self.var_start).grid(row=0, column=1,
                                                      padx=(4, 18))

        ttk.Label(params, text="A episodio:").grid(row=0, column=2,
                                                   sticky="w")
        self.var_end = tk.StringVar(value="10")
        ttk.Spinbox(params, from_=0, to=99999, width=8,
                    textvariable=self.var_end).grid(row=0, column=3,
                                                    padx=(4, 18))

        ttk.Label(params, text="Prefisso:").grid(row=0, column=4, sticky="w")
        self.var_prefisso = tk.StringVar(value="Episode ")
        ttk.Entry(params, width=14, textvariable=self.var_prefisso).grid(
            row=0, column=5, padx=(4, 0))

        # --- Pulsanti ---
        bottoni = ttk.Frame(main)
        bottoni.grid(row=7, column=0, columnspan=2, pady=(16, 0))
        self.btn_avvia = ttk.Button(bottoni, text="Genera copertine",
                                    command=self._avvia)
        self.btn_avvia.pack(side="left", padx=4)
        self.btn_stop = ttk.Button(bottoni, text="Ferma",
                                   command=self._ferma, state="disabled")
        self.btn_stop.pack(side="left", padx=4)

        # --- Barra di avanzamento ---
        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.grid(row=8, column=0, columnspan=2, sticky="ew",
                           pady=(16, 0))

        # --- Log ---
        ttk.Label(main, text="Log:").grid(row=9, column=0, sticky="w",
                                          pady=(12, 0))
        self.txt_log = tk.Text(main, height=10, state="disabled",
                               wrap="word")
        self.txt_log.grid(row=10, column=0, columnspan=2, sticky="nsew",
                          pady=(4, 0))

        main.columnconfigure(0, weight=1)
        main.rowconfigure(10, weight=1)

    # ------------------------------------------------------------------
    # Azioni
    # ------------------------------------------------------------------
    def _scegli_template(self):
        path = filedialog.askopenfilename(
            title="Scegli il template SVG",
            filetypes=[("File SVG", "*.svg"), ("Tutti i file", "*.*")])
        if path:
            self.var_template.set(path)

    def _scegli_cartella(self, variabile):
        path = filedialog.askdirectory(title="Scegli la cartella")
        if path:
            variabile.set(path)

    def _avvia(self):
        if not CAIROSVG_OK:
            messagebox.showerror(
                "Dipendenza mancante",
                "Il modulo 'cairosvg' non e' installato.\n"
                "Installalo con:\n\npip install cairosvg")
            return

        template = self.var_template.get().strip()
        if not template:
            messagebox.showwarning("Dati mancanti",
                                   "Seleziona il file template SVG.")
            return
        if not Path(template).is_file():
            messagebox.showerror("File non trovato",
                                 f"Il file non esiste:\n{template}")
            return
        try:
            start_ep = int(self.var_start.get())
            end_ep = int(self.var_end.get())
        except ValueError:
            messagebox.showwarning(
                "Errore", "I numeri di episodio devono essere interi.")
            return
        if end_ep < start_ep:
            messagebox.showwarning(
                "Errore", "L'episodio finale deve essere maggiore o uguale "
                          "a quello iniziale.")
            return

        self.lavoro_attivo = True
        self.btn_avvia.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.progress.configure(value=0, maximum=(end_ep - start_ep + 1))

        threading.Thread(
            target=self._lavora,
            args=(template, self.var_cartella_svg.get(),
                  self.var_cartella_png.get(), start_ep, end_ep,
                  self.var_prefisso.get()),
            daemon=True,
        ).start()

    def _ferma(self):
        self.lavoro_attivo = False

    # ------------------------------------------------------------------
    # Elaborazione (in un thread separato)
    # ------------------------------------------------------------------
    def _lavora(self, template_path, cartella_svg, cartella_png,
                start_ep, end_ep, prefisso):
        try:
            ET.register_namespace("", "http://www.w3.org/2000/svg")

            path_svg = Path(cartella_svg)
            path_png = Path(cartella_png)
            path_svg.mkdir(parents=True, exist_ok=True)
            path_png.mkdir(parents=True, exist_ok=True)

            for ep in range(start_ep, end_ep + 1):
                if not self.lavoro_attivo:
                    self._log("Elaborazione interrotta dall'utente.")
                    return

                try:
                    tree = ET.parse(template_path)
                    root = tree.getroot()
                except ET.ParseError as err:
                    self._log(f"ERRORE: template SVG non valido: {err}")
                    return

                target = root.find(".//*[@id='ep_number']")
                if target is None:
                    self._log("ERRORE: id='ep_number' non trovato nel "
                              "template. Controlla il file e riprova.")
                    return
                target.text = f"{prefisso}{ep}"

                file_svg = path_svg / f"episode_{ep:02d}.svg"
                tree.write(file_svg, encoding="utf-8", xml_declaration=True)

                file_png = path_png / f"episode_{ep:02d}.png"
                cairosvg.svg2png(url=str(file_svg), write_to=str(file_png))

                self._log(f"Creati SVG e PNG per l'episodio {ep}")
                self.log_queue.put(("progress", 1))

            self._log(f"Fatto! Generati {end_ep - start_ep + 1} episodi.")
        except Exception as err:  # errori imprevisti (cartelle, permessi...)
            self._log(f"ERRORE imprevisto: {err}")
        finally:
            self.log_queue.put(("done", None))

    # ------------------------------------------------------------------
    # Log e stato (solo thread GUI)
    # ------------------------------------------------------------------
    def _log(self, messaggio):
        self.log_queue.put(("log", messaggio))

    def _svuota_log_queue(self):
        try:
            while True:
                tipo, valore = self.log_queue.get_nowait()
                if tipo == "log":
                    self.txt_log.configure(state="normal")
                    self.txt_log.insert("end", valore + "\n")
                    self.txt_log.see("end")
                    self.txt_log.configure(state="disabled")
                elif tipo == "progress":
                    self.progress.step(valore)
                elif tipo == "done":
                    self.btn_avvia.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self._svuota_log_queue)


if __name__ == "__main__":
    app = App()
    app.mainloop()
