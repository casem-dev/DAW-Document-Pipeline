from pathlib import Path

def raiz_academica(base):
    config = base / ".env.daw_root"
    if not config.exists():
        return base.parent.parent
    ruta = Path(config.read_text(encoding="utf-8").strip()).expanduser()
    if not ruta.is_absolute() or not ruta.is_dir():
        raise RuntimeError("Ruta academica no disponible")
    return ruta.resolve()
