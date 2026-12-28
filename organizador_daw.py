from pathlib import Path
import unicodedata
from pypdf import PdfWriter
import re

ruta = Path(__file__).resolve().parent
from rutas_daw import raiz_academica
ruta_daw = raiz_academica(ruta)

print("Organizador académico DAW")
print("Carpeta DAW:", ruta_daw)

def ordenar_pdf(archivo):
    carpeta = archivo.parent.name

    coincidencia = re.fullmatch(
        r"(?:Tema\s*)?(\d+)",
        carpeta.strip(),
        re.IGNORECASE
    )

    if coincidencia:
        return (int(coincidencia.group(1)), archivo.name)

    return (999, archivo.name)

def clasificar_pdf(archivo):
    nombre = archivo.stem.lower()
    nombre = unicodedata.normalize("NFD", nombre)
    nombre = "".join(
        c for c in nombre
        if not unicodedata.combining(c)
    )

    if "solucion" in nombre:
        return "Soluciones"
    elif "actividad" in nombre:
        return "Actividades"
    elif "anexo" in nombre:
        return "Anexos"
    elif "recursos" in nombre:
        return "Recursos"
    else:
        return "Teoría"


categorias = ["Teoría", "Anexos", "Actividades",
              "Soluciones", "Recursos"]


asignaturas = [
    "Base de Datos",
    "Digitalización aplicada a los sectores productivos",
    "Entornos de desarrollo",
    "Itinerario personal para la empleabilidad I",
    "Lenguaje de Marcas",
    "Programación",
    "Sistemas Informaticos",
    "Sostenibilidad aplicada al sistema productivo"
]  

print("\nVERIFICACIÓN DE ASIGNATURAS")

for asignatura in asignaturas:
    carpeta = ruta_daw / asignatura
    print(asignatura, ":", carpeta.is_dir())

def procesar_asignatura(asignatura):
    carpeta = ruta_daw / asignatura

    if not carpeta.is_dir():
        print(f"Carpeta no encontrada: {asignatura}")
        return

    print(f"\nProcesando: {asignatura}")  

    archivos_pdf = sorted(
        carpeta.rglob("*.pdf"),
        key=ordenar_pdf
    )

    print("PDF encontrados:", len(archivos_pdf)) 

    ruta_salida = ruta / "PDF_GENERADOS" / asignatura

    ruta_salida.mkdir(parents=True, exist_ok=True)

    print("Carpeta de salida:", ruta_salida)

    for categoria in categorias:
        documentos = [
            archivo for archivo in archivos_pdf
            if clasificar_pdf(archivo) == categoria
        ] 

        if documentos:
            escritor = PdfWriter()

            for documento in documentos:
                escritor.append(
                    documento,
                    outline_item=documento.stem
                )

            destino = ruta_salida / f"{asignatura}_{categoria}.pdf"

            escritor.write(destino)
            escritor.close()

            print(f"PDF generado: {destino.name}")  

for asignatura in asignaturas:
    procesar_asignatura(asignatura) 