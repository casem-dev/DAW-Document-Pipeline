"""Ejecuta el pipeline DAW existente de forma segura, sin modificar los originales.

Uso:
    python actualizar_daw.py           # prueba sin publicar
    python actualizar_daw.py --aplicar # publica si todas las comprobaciones pasan
"""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from pypdf import PdfReader

from rutas_daw import raiz_academica
BASE = Path(__file__).resolve().parent
RAIZ = raiz_academica(BASE)
SCRIPTS = ("organizador_daw.py", "validar_daw.py", "preparar_tutor.py")
SALIDAS = ("PDF_GENERADOS", "PDF_TUTOR")
ASIGNATURAS = (
    "Base de Datos",
    "Digitalización aplicada a los sectores productivos",
    "Entornos de desarrollo",
    "Itinerario personal para la empleabilidad I",
    "Lenguaje de Marcas",
    "Programación",
    "Sistemas Informaticos",
    "Sostenibilidad aplicada al sistema productivo",
)


def paginas(archivo):
    return len(PdfReader(archivo).pages)


def ejecutar(script, temporal):
    print(f"\n=== {script} ===", flush=True)
    resultado = subprocess.run(
        [sys.executable, "-u", str(temporal / script)],
        cwd=temporal, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    print(resultado.stdout, end="", flush=True)
    errores = ("ERROR:", "REVISAR:", "Carpeta no encontrada:", "AVISO: No hay documentos")
    if resultado.returncode or any(
        linea.strip().startswith(errores) for linea in resultado.stdout.splitlines()
    ):
        raise RuntimeError(f"{script} detectó errores. No se publicarán los PDF.")


def comprobar(temporal):
    origen = temporal / "PDF_GENERADOS"
    tutor = temporal / "PDF_TUTOR"
    esperados = {f"{a}_Completo.pdf" for a in ASIGNATURAS}
    encontrados = {p.name for p in tutor.glob("*.pdf")}
    if encontrados != esperados:
        raise RuntimeError(
            f"Inventario incorrecto. Faltan: {sorted(esperados - encontrados)}; "
            f"sobran: {sorted(encontrados - esperados)}"
        )
    print("\n=== Comprobación final ===")
    total = 0
    for asignatura in ASIGNATURAS:
        nombre = f"{asignatura}_Completo.pdf"
        actual = paginas(tutor / nombre)
        previsto = sum(
            paginas(p) for p in (origen / asignatura).glob("*.pdf")
        )
        if actual == 0 or actual != previsto:
            raise RuntimeError(f"Número de páginas incorrecto: {asignatura}")
        anterior = BASE / "PDF_TUTOR" / nombre
        if anterior.is_file() and actual < paginas(anterior):
            raise RuntimeError(
                f"{asignatura} tiene menos páginas que la versión vigente. "
                "Revisa las fuentes antes de sustituirla."
            )
        print(f"OK: {asignatura}: {actual} páginas")
        total += actual
    print(f"TOTAL: {len(esperados)} PDF, {total} páginas")


def publicar(temporal):
    # Se conserva cualquier respaldo anterior y se crea uno nuevo por ejecución.
    raiz = BASE / "PDF_GENERADOS_RESPALDO"
    raiz.mkdir(exist_ok=True)
    respaldo = Path(tempfile.mkdtemp(
        prefix=datetime.now().strftime("%Y%m%d_%H%M%S_"), dir=raiz
    ))
    anteriores, publicados = [], []
    try:
        # Antes de mover resultados nuevos, se guardan las dos salidas vigentes.
        for nombre in SALIDAS:
            destino = BASE / nombre
            if destino.exists():
                destino.rename(respaldo / nombre)
                anteriores.append(nombre)
        for nombre in SALIDAS:
            (temporal / nombre).rename(BASE / nombre)
            publicados.append(nombre)
    except BaseException:
        # Si una publicación falla, intenta restaurar los resultados originales.
        for nombre in reversed(publicados):
            (BASE / nombre).rename(temporal / nombre)
        for nombre in reversed(anteriores):
            (respaldo / nombre).rename(BASE / nombre)
        raise
    print(f"\nActualización local completada. Respaldo: {respaldo}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Publicar PDF validados")
    args = parser.parse_args()
    for nombre in SCRIPTS:
        if not (BASE / nombre).is_file():
            raise RuntimeError(f"No se encuentra {nombre} junto al lanzador.")
    for asignatura in ASIGNATURAS:
        if not (RAIZ / asignatura).is_dir():
            raise RuntimeError(f"Falta la carpeta de origen: {asignatura}")
    # Carpeta hermana: conserva la relación ruta.parent.parent de tus scripts.
    # No se reutilizan PDF antiguos en este entorno temporal.
    with tempfile.TemporaryDirectory(prefix=".daw_pipeline_", dir=BASE.parent) as tmp:
        temporal = Path(tmp)
        shutil.copy2(BASE / 'rutas_daw.py', temporal / 'rutas_daw.py')
        if (BASE / '.env.daw_root').is_file():
            shutil.copy2(BASE / '.env.daw_root', temporal / '.env.daw_root')
        for nombre in SCRIPTS:
            shutil.copy2(BASE / nombre, temporal / nombre)
        for nombre in SCRIPTS:
            ejecutar(nombre, temporal)
        comprobar(temporal)
        if args.aplicar:
            publicar(temporal)
        else:
            print("\nPRUEBA SUPERADA. No se han publicado ni sustituido PDF.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        sys.exit(1)
