# DAW Document Pipeline

Pipeline de automatización documental desarrollado en Python para organizar, validar y consolidar material académico de Desarrollo de Aplicaciones Web (DAW), facilitando su utilización con tutores basados en inteligencia artificial.

## Funcionalidades

- Detección recursiva de documentos PDF.
- Clasificación automática por asignatura y categoría.
- Ordenación de temas mediante expresiones regulares.
- Normalización de caracteres.
- Consolidación de documentos con marcadores de navegación.
- Validación del número de páginas y presencia de archivos.
- Generación de documentos preparados para un tutor académico IA.

## Arquitectura

```mermaid
flowchart TD
    A[Material académico] --> B[organizador_daw.py]
    B --> C[validar_daw.py]
    C --> D[preparar_tutor.py]
    D --> E[PDF consolidados]
    E -->|Carga manual| F[Tutor académico IA]
```

## Tecnologías

- Python
- pypdf
- pathlib
- Expresiones regulares
- Git y GitHub

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

El proyecto requiere la estructura de carpetas académicas prevista en los scripts.

```bash
python organizador_daw.py
python validar_daw.py
python preparar_tutor.py
```

## Resultados del caso de uso

- 8 asignaturas.
- 72 temas.
- 27 PDF por categorías.
- 8 documentos consolidados.
- 1.601 páginas de material académico.

## Limitaciones

La validación de páginas no garantiza la exactitud del contenido académico.
La incorporación de documentos al tutor es manual.
La coordinación con Dot está pendiente de desarrollo.

## Privacidad

El repositorio excluye los documentos académicos originales, datos personales, archivos generados y entornos virtuales.

## Autor

Casem Dev | Estudiante de DAW

Proyecto de aprendizaje aplicado a la automatización y la inteligencia artificial.
