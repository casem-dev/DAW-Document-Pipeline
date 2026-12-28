from pathlib import Path
from pypdf import PdfReader
import unicodedata

ruta = Path(__file__).resolve().parent
from rutas_daw import raiz_academica
ruta_daw = raiz_academica(ruta)
ruta_generados = ruta / "PDF_GENERADOS"

print("VALIDADOR DOCUMENTAL DAW")
print("Carpeta original:", ruta_daw)
print("Carpeta generada:", ruta_generados)

def contar_paginas(archivo):
    lector = PdfReader(archivo)
    return len(lector.pages)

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

categorias = [
    "Teoría",
    "Anexos",
    "Actividades",
    "Soluciones",
    "Recursos"
]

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

def obtener_originales(asignatura, categoria):
    carpeta = ruta_daw / asignatura

    archivos = [
        archivo for archivo in carpeta.rglob("*.pdf")
        if clasificar_pdf(archivo) == categoria
    ]

    return archivos 

def validar_categoria(asignatura, categoria):
    originales = obtener_originales(asignatura, categoria)

    generado = ruta_generados / asignatura / f"{asignatura}_{categoria}.pdf"

    if not originales:
        if generado.exists():
            print(f"REVISAR: {categoria} - PDF inesperado")
            return False

        print(f"OMITIDO: {categoria} - Sin originales")
        return True

    if not generado.exists():
        print(f"ERROR: {categoria} - PDF no encontrado")
        return False

    paginas_originales = sum(
        contar_paginas(archivo) for archivo in originales
    )

    paginas_generadas = contar_paginas(generado)

    if paginas_originales == paginas_generadas:
        print(f"OK: {categoria} - {paginas_generadas} páginas")
        return True

    print(f"ERROR: {categoria} - Páginas no coincidentes")
    return False

for asignatura in asignaturas:
    print(f"\nVALIDANDO: {asignatura}")

    if not (ruta_daw / asignatura).is_dir():
        print("ERROR: Carpeta original no encontrada")
        continue

    for categoria in categorias:
        try:
            validar_categoria(asignatura, categoria)
        except Exception as error:
            print(f"ERROR: {categoria} - {error}")