"""Actualiza el pipeline DAW y sincroniza únicamente los ocho PDF del tutor.

Configuración inicial (arrastrar la carpeta DAW_PDF_TUTOR de Finder a Terminal):
    python sincronizar_tutor.py --configurar RUTA_CARPETA
Primera sincronización, sin volver a generar los PDF:
    python sincronizar_tutor.py --solo-sincronizar
Uso habitual (actualiza, valida, respalda y sincroniza):
    python sincronizar_tutor.py
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from actualizar_daw import ASIGNATURAS
from pypdf import PdfReader

BASE = Path(__file__).resolve().parent
CONFIG = BASE / ".env.drive"  # Excluido por .gitignore (.env.*).
ORIGEN = BASE / "PDF_TUTOR"
ESPERADOS = {f"{a}_Completo.pdf" for a in ASIGNATURAS}


def normalizar(nombre):
    return unicodedata.normalize("NFC", nombre)


def verificar_destino(ruta):
    """Solo acepta la carpeta académica existente, no crea otra por error."""
    destino = Path(ruta).expanduser().resolve(strict=True)
    cloud = (Path.home() / "Library" / "CloudStorage").resolve()
    if not destino.is_dir() or destino.name != "DAW_PDF_TUTOR":
        raise RuntimeError("Selecciona la carpeta DAW_PDF_TUTOR en Google Drive.")
    if not destino.is_relative_to(cloud):
        raise RuntimeError("La carpeta no está dentro de CloudStorage de macOS.")
    partes = destino.relative_to(cloud).parts
    if len(partes) < 3 or not partes[0].startswith("GoogleDrive-"):
        raise RuntimeError("No se reconoce la ubicación de Google Drive.")
    return destino


def inventario(carpeta):
    archivos = {}
    for p in carpeta.iterdir():
        if p.suffix.lower() == ".pdf":
            nombre = normalizar(p.name)
            if p.is_symlink() or not p.is_file() or nombre in archivos:
                raise RuntimeError(f"Archivo no válido o duplicado: {p.name}")
            archivos[nombre] = p
    return archivos


def verificar_origen():
    archivos = inventario(ORIGEN)
    if set(archivos) != ESPERADOS:
        raise RuntimeError(
            f"Inventario local incorrecto. Faltan: {sorted(ESPERADOS - set(archivos))}; "
            f"sobran: {sorted(set(archivos) - ESPERADOS)}"
        )
    total = 0
    for archivo in archivos.values():
        paginas = len(PdfReader(archivo).pages)
        if paginas <= 0:
            raise RuntimeError(f"PDF vacío: {archivo.name}")
        total += paginas
    print(f"Origen verificado: {len(archivos)} PDF, {total} páginas.")
    return archivos


def verificar_inventario_destino(destino):
    archivos = inventario(destino)
    otros = set(archivos) - ESPERADOS
    if otros:
        raise RuntimeError(f"PDF inesperados en Drive: {sorted(otros)}. No se borrará nada.")
    return archivos


def huella(archivo):
    with archivo.open("rb") as f:
        return sha256_file(f)


def sha256_file(f):
    digest = sha256()
    for bloque in iter(lambda: f.read(1024 * 1024), b""):
        digest.update(bloque)
    return digest.hexdigest()


def sincronizar(destino):
    archivos = verificar_origen()
    existentes = verificar_inventario_destino(destino)
    cambios = 0
    for nombre in sorted(archivos):
        origen = archivos[nombre]
        salida = existentes.get(nombre, destino / nombre)
        codigo = huella(origen)
        if salida.exists() and huella(salida) == codigo:
            print(f"SIN CAMBIOS: {nombre}")
            continue
        if salida.exists() and len(PdfReader(salida).pages) > len(PdfReader(origen).pages):
            raise RuntimeError(f"Drive contiene más páginas: {nombre}. No se sustituirá.")
        # Verificar una copia temporal antes de sustituir cada PDF.
        # No se eliminan archivos ajenos ni se modifica el origen.
        fd, tmp = tempfile.mkstemp(prefix=".daw_sync_", suffix=".tmp", dir=destino)
        os.close(fd)
        temporal = Path(tmp)
        try:
            shutil.copyfile(origen, temporal)
            if huella(temporal) != codigo:
                raise RuntimeError(f"Error de integridad: {nombre}")
            os.replace(temporal, salida)
        finally:
            temporal.unlink(missing_ok=True)
        if huella(salida) != codigo:
            raise RuntimeError(f"Error al comprobar el destino: {nombre}")
        cambios += 1
        print(f"OK: {nombre}")
    print(f"\n8 PDF verificados en la carpeta local de Drive; {cambios} actualizados.")
    print("Google Drive debe terminar la subida. La verificación en la nube es independiente.")


def main():
    parser = ArgumentParser(description=__doc__)
    opciones = parser.add_mutually_exclusive_group()
    opciones.add_argument("--configurar", metavar="CARPETA")
    opciones.add_argument("--solo-sincronizar", action="store_true")
    args = parser.parse_args()
    if args.configurar:
        destino = verificar_destino(args.configurar)
        verificar_origen()
        verificar_inventario_destino(destino)
        # Configuración exclusivamente local, sin credenciales.
        CONFIG.write_text(str(destino) + "\n", encoding="utf-8")
        print(f"Destino: {destino}")
        print("CONFIGURACIÓN CORRECTA. No se ha copiado ningún PDF.")
        return
    if not CONFIG.is_file():
        raise RuntimeError("Primero ejecuta --configurar con la carpeta de Drive.")
    destino = verificar_destino(CONFIG.read_text(encoding="utf-8").strip())
    verificar_inventario_destino(destino)
    if not args.solo_sincronizar:
        subprocess.run(
            [sys.executable, "-u", str(BASE / "actualizar_daw.py"), "--aplicar"],
            cwd=BASE, check=True,
        )
    sincronizar(destino)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        sys.exit(1)
