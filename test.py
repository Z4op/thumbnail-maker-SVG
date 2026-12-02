from pathlib import Path
import xml.etree.ElementTree as ET
import cairosvg


def genera_e_converti(
    template_path,
    cartella_svg,
    cartella_png,
    start_ep,
    end_ep,
    prefisso="Episode ",
):
  # Registra il namespace SVG standard
  ET.register_namespace("", "http://www.w3.org/2000/svg")

  # Crea le cartelle se non esistono
  path_svg = Path(cartella_svg)
  path_png = Path(cartella_png)
  path_svg.mkdir(parents=True, exist_ok=True)
  path_png.mkdir(parents=True, exist_ok=True)

  for ep in range(start_ep, end_ep + 1):
    # Carica il template
    tree = ET.parse(template_path)
    root = tree.getroot()

    # Cerca l'elemento con id="ep_number"
    target = root.find(".//*[@id='ep_number']")

    if target is not None:
      target.text = f"{prefisso}{ep}"
    else:
      print(
          f"Attenzione: id='ep_number' non trovato nel template {template_path}"
      )
      break

    # 1. Salva il file SVG temporaneo o definitivo
    file_svg = path_svg / f"episode_{ep:02d}.svg"
    tree.write(file_svg, encoding="utf-8", xml_declaration=True)

    # 2. Converte il file SVG appena salvato in formato PNG
    file_png = path_png / f"episode_{ep:02d}.png"
    cairosvg.svg2png(url=str(file_svg), write_to=str(file_png))

    print(f"Creato SVG e PNG per l'episodio {ep}")


if __name__ == "__main__":
  # Configurazione
  FILE_TEMPLATE = input("inserire il nome del fiel: ")  # Il tuo file SVG originale
  CARTELLA_OUTPUT = "output_svg"  # Cartella dove salvare i file generati

  genera_e_converti(
      template_path=FILE_TEMPLATE,
      cartella_svg=".",
      cartella_png="../copertine",
      start_ep=int(input("Inserire da che numero ti servono: ")),
      end_ep=int(input("inserire la fine delle copertine: ")),
      prefisso="Episode ",
  )
