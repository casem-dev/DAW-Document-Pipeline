"""Programación local del DAW Document Pipeline mediante launchd (macOS).
No se conecta a Canvas ni utiliza tokens.

python automatizar_pipeline.py --instalar     # diario a las 07:30 + prueba
python automatizar_pipeline.py --estado       # estado del servicio y último log
python automatizar_pipeline.py --ejecutar     # prueba manual
python automatizar_pipeline.py --desinstalar  # quitar la programación
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent
from rutas_daw import raiz_academica
RAIZ = raiz_academica(BASE)
PYTHON = BASE / ".venv" / "bin" / "python"
SCRIPT = BASE / "sincronizar_tutor.py"
ESTADO = BASE / ".env.pipeline_local_estado.json"
LOCK = BASE / ".env.pipeline_local.lock"
LABEL = "dev.casem.daw.pipeline-local"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOG = Path.home() / "Library" / "Logs" / "DAW-Pipeline" / "automatizacion.log"
DOMINIO = f"gui/{os.getuid()}"
SERVICIO = f"{DOMINIO}/{LABEL}"
LAUNCHCTL = "/bin/launchctl"


def fecha():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def huella(p):
    digest = hashlib.sha256()
    with p.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def inventario():
    from actualizar_daw import ASIGNATURAS
    resultado = {}
    for asignatura in ASIGNATURAS:
        carpeta = RAIZ / asignatura
        if not carpeta.is_dir() or carpeta.is_symlink():
            raise RuntimeError(f"Carpeta original no disponible: {asignatura}")
        pdfs = sorted(carpeta.rglob("*.pdf"))
        if not pdfs:
            raise RuntimeError(f"No se encontraron PDF en {asignatura}")
        for p in pdfs:
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(carpeta.resolve()):
                raise RuntimeError(f"PDF no válido: {p.name}")
            resultado[str(p.relative_to(RAIZ))] = huella(p)
    return resultado


def leer_estado():
    if not ESTADO.exists():
        return None
    if ESTADO.is_symlink():
        raise RuntimeError("Registro de estado no válido.")
    datos = json.loads(ESTADO.read_text(encoding="utf-8"))
    if datos.get("version") != 1 or not isinstance(datos.get("pdfs"), dict):
        raise RuntimeError("Registro de estado no reconocido.")
    return datos["pdfs"]


def guardar_estado(datos):
    fd, nombre = tempfile.mkstemp(prefix=".env.pipeline_local.", dir=BASE)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "fecha": fecha(), "pdfs": datos}, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(nombre, ESTADO)
    finally:
        Path(nombre).unlink(missing_ok=True)


@contextmanager
def bloqueo():
    # Exclusión mutua entre ejecuciones de este programador.
    if LOCK.is_symlink():
        raise RuntimeError("Archivo de bloqueo no válido.")
    with LOCK.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Ya hay una ejecución del programador en curso.")
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def verificar_configuracion():
    if not PYTHON.is_file() or not SCRIPT.is_file():
        raise RuntimeError("Falta el entorno .venv o sincronizar_tutor.py.")
    if not (BASE / ".env.drive").is_file():
        raise RuntimeError("Falta la configuración de Drive existente.")


def ejecutar():
    print(f"INICIO AUTOMATIZACIÓN LOCAL | {fecha()}", flush=True)
    verificar_configuracion()
    with bloqueo():
        actual = inventario()
        anterior = leer_estado()
        if anterior is not None:
            ausentes = set(anterior) - set(actual)
            if ausentes:
                raise RuntimeError(f"Faltan {len(ausentes)} PDF previamente registrados. Revisar antes de publicar.")
        # La primera ejecución establece una referencia tras regenerar.
        # Si las fuentes no cambian, verifica únicamente las copias del tutor.
        argumentos = [str(PYTHON), "-u", str(SCRIPT)]
        if actual == anterior:
            argumentos.append("--solo-sincronizar")
            print("SIN CAMBIOS EN FUENTES: no se regeneran los PDF.", flush=True)
        else:
            print("PRIMERA EJECUCIÓN O CAMBIOS: regenerar, validar, respaldar y sincronizar.", flush=True)
        subprocess.run(argumentos, cwd=BASE, check=True)
        if inventario() != actual:
            raise RuntimeError("Las fuentes cambiaron durante la ejecución; no se registra como completada.")
        guardar_estado(actual)
        print(f"AUTOMATIZACIÓN LOCAL CORRECTA | {fecha()}", flush=True)
        print("Verificación de la subida a Drive en la nube: independiente.", flush=True)


def configuracion_plist():
    return {
        "Label": LABEL,
        "ProgramArguments": [str(PYTHON), "-u", str(BASE / "automatizar_pipeline.py"), "--ejecutar"],
        "WorkingDirectory": str(BASE),
        "StartCalendarInterval": {"Hour": 7, "Minute": 30},
        "StandardOutPath": str(LOG),
        "StandardErrorPath": str(LOG),
        "RunAtLoad": False,
    }


def launchctl(*args, check=True):
    return subprocess.run([LAUNCHCTL, *args], text=True, capture_output=True, check=check)


def esta_cargado():
    return launchctl("print", SERVICIO, check=False).returncode == 0


def verificar_plist_propio():
    if PLIST.is_symlink():
        raise RuntimeError("La configuración del servicio es un enlace; no se modifica.")
    if PLIST.exists() and plistlib.loads(PLIST.read_bytes()) != configuracion_plist():
        raise RuntimeError("Ya existe una configuración diferente con ese nombre. No se sustituye.")


def comprobar_mac():
    if sys.platform != "darwin":
        raise RuntimeError("La instalación de launchd debe hacerse en tu Mac.")


def instalar():
    comprobar_mac()
    verificar_configuracion()
    verificar_plist_propio()
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    if LOG.is_symlink():
        raise RuntimeError("El registro de ejecución no es válido.")
    LOG.touch(exist_ok=True)
    if esta_cargado() and not PLIST.exists():
        raise RuntimeError("El servicio ya existe sin configuración reconocida.")
    if not PLIST.exists():
        with PLIST.open("xb") as f:
            plistlib.dump(configuracion_plist(), f)
    if not esta_cargado():
        launchctl("bootstrap", DOMINIO, str(PLIST))
    if not esta_cargado():
        raise RuntimeError("No se pudo verificar el servicio en launchd.")
    print("PROGRAMACIÓN INSTALADA: todos los días a las 07:30.", flush=True)
    print("Iniciando prueba real en segundo plano...", flush=True)
    offset = LOG.stat().st_size
    launchctl("kickstart", SERVICIO)
    # Confirmación de la prueba real, no solo de la carga del plist.
    limite = time.monotonic() + 90
    while time.monotonic() < limite:
        with LOG.open("rb") as f:
            f.seek(offset)
            ultimas = f.read().decode("utf-8", errors="replace")
        if "AUTOMATIZACIÓN LOCAL CORRECTA |" in ultimas:
            print("\nPRUEBA EN SEGUNDO PLANO SUPERADA.")
            print("\n".join(ultimas.splitlines()[-8:]))
            return
        if "AUTOMATIZACIÓN LOCAL DETENIDA:" in ultimas:
            print("\nPRUEBA DETENIDA. Últimas líneas:")
            print("\n".join(ultimas.splitlines()[-12:]))
            print(f"Registro: {LOG}")
            raise RuntimeError("El servicio está instalado, pero la prueba ha fallado.")
        time.sleep(2)
    print("Servicio instalado. La prueba aún no ha confirmado su resultado.")
    print("Consulta el estado con --estado.")


def estado():
    comprobar_mac()
    print("PROGRAMACIÓN:", "cargada" if esta_cargado() else "no cargada")
    print("HORARIO: 07:30 (si el usuario ha iniciado sesión)")
    if LOG.is_file():
        with LOG.open("rb") as f:
            f.seek(max(0, LOG.stat().st_size - 24000))
            ultimas = f.read().decode("utf-8", errors="replace")
        print("\n".join(ultimas.splitlines()[-20:]))
    else:
        print("Todavía no existe un registro de ejecución.")


def desinstalar():
    comprobar_mac()
    verificar_plist_propio()
    with bloqueo():
        if esta_cargado():
            launchctl("bootout", SERVICIO)
        PLIST.unlink(missing_ok=True)
    print("Programación retirada. No se han eliminado PDF, respaldos ni registros.")


def main():
    parser = ArgumentParser(description=__doc__)
    opciones = parser.add_mutually_exclusive_group(required=True)
    for nombre in ("instalar", "estado", "ejecutar", "desinstalar"):
        opciones.add_argument(f"--{nombre}", action="store_true")
    args = parser.parse_args()
    if args.instalar:
        instalar()
    elif args.estado:
        estado()
    elif args.desinstalar:
        desinstalar()
    else:
        ejecutar()


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(f"AUTOMATIZACIÓN LOCAL DETENIDA: proceso con código {e.returncode}.", file=sys.stderr, flush=True)
        if e.stderr:
            print(e.stderr.strip(), file=sys.stderr, flush=True)
        sys.exit(1)
    except Exception as e:
        print(f"AUTOMATIZACIÓN LOCAL DETENIDA: {e}", file=sys.stderr, flush=True)
        sys.exit(1)
