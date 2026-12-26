from pathlib import Path
from pypdf import PdfWriter, PdfReader

ruta_base = Path(__file__).resolve().parent
ruta_origen = ruta_base / "PDF_GENERADOS"
ruta_destino = ruta_base / "PDF_TUTOR"

categorias = [
    "Teoría",
    "Actividades",
    "Soluciones",
    "Anexos",
    "Recursos"
]

ruta_destino.mkdir(exist_ok=True)

for carpeta in sorted(ruta_origen.iterdir()):

    if not carpeta.is_dir():
        continue

    asignatura = carpeta.name
    writer = PdfWriter()
    paginas_esperadas = 0

    print(f"\nProcesando: {asignatura}")

    for categoria in categorias:

        archivo = carpeta / f"{asignatura}_{categoria}.pdf"

        if archivo.exists():
            paginas = len(PdfReader(archivo).pages)
            paginas_esperadas += paginas

            writer.append(
                str(archivo),
                outline_item=categoria,
                import_outline=True
            )

            print(f"  {categoria}: {paginas} páginas")

    if paginas_esperadas == 0:
        print("AVISO: No hay documentos")
        continue

    destino = ruta_destino / f"{asignatura}_Completo.pdf"

    with open(destino, "wb") as salida:
        writer.write(salida)

    writer.close()

    paginas_finales = len(PdfReader(destino).pages)

    if paginas_finales == paginas_esperadas:
        print(f"OK: {paginas_finales} páginas")
    else:
        print("ERROR: Las páginas no coinciden")

print("\nProceso finalizado")