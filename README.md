# DAW Document Pipeline

Pipeline de automatización documental en Python para organizar, validar, consolidar y sincronizar material académico de Desarrollo de Aplicaciones Web (DAW). El objetivo es mantener una fuente documental actualizada para el estudio asistido por inteligencia artificial, con controles de integridad, trazabilidad y privacidad.

## Funcionalidades

- Detección recursiva de documentos PDF y clasificación por asignatura y categoría.
- Ordenación de temas mediante expresiones regulares y normalización de caracteres.
- Consolidación con marcadores de navegación.
- Validación del número de páginas y de la presencia de archivos.
- Generación de un PDF consolidado por asignatura.
- Publicación local de resultados validados y respaldo de las versiones anteriores.
- Sincronización selectiva de los ocho PDF mediante Google Drive para escritorio.
- Comparación SHA-256 para evitar copiar archivos idénticos.
- Automatización local mediante `launchd` en macOS, con registro de ejecuciones y detección de cambios en las fuentes.

## Arquitectura

```mermaid
flowchart TD
    A["Material académico descargado manualmente"] --> B["Carpetas originales por asignatura"]
    S["launchd: ejecución diaria 07:30"] --> C["automatizar_pipeline.py"]
    B --> C
    C --> D{"¿Cambios en los originales?"}
    D -->|Sí o primera ejecución| E["sincronizar_tutor.py"]
    E --> F["actualizar_daw.py"]
    F --> G["organizador_daw.py"]
    G --> H["validar_daw.py"]
    H --> I["preparar_tutor.py"]
    I --> J["Comprobación final y respaldo"]
    J --> K["PDF_TUTOR: 8 PDF"]
    D -->|No| L["Verificar copias existentes"]
    K --> L
    L --> M["Comparación SHA-256 y copia a Drive"]
    M --> N["Google Drive para escritorio"]
    N --> O["Tutor académico IA"]
```

El lanzador ejecuta los scripts de procesamiento en una carpeta temporal antes de publicar los resultados. Si detecta una incidencia de validación, se detiene. La automatización local no solicita credenciales del campus ni accede a él.

## Componentes

| Archivo | Responsabilidad |
| --- | --- |
| `organizador_daw.py` | Clasificar y consolidar PDF por categoría. |
| `validar_daw.py` | Comparar los PDF generados con los originales. |
| `preparar_tutor.py` | Crear un manual consolidado por asignatura. |
| `actualizar_daw.py` | Ejecutar el pipeline en un entorno temporal, validar, respaldar y publicar. |
| `sincronizar_tutor.py` | Verificar y sincronizar las copias destinadas al tutor. |
| `automatizar_pipeline.py` | Detectar cambios, programar la ejecución local y consultar su estado. |

## Tecnologías

- Python y pypdf.
- pathlib, expresiones regulares y normalización Unicode.
- SHA-256, JSON y subprocess.
- launchd y Google Drive para escritorio (macOS).
- Git y GitHub.

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

El proyecto requiere la estructura de carpetas académicas prevista en los scripts. Las ocho carpetas originales de asignaturas deben encontrarse dos niveles por encima de la carpeta que contiene los scripts. Los materiales y la configuración local no se incluyen en el repositorio.

## Uso manual

Prueba de procesamiento sin sustituir resultados:

```bash
python actualizar_daw.py
```

Publicación local, únicamente si las comprobaciones son satisfactorias:

```bash
python actualizar_daw.py --aplicar
```

Para configurar Google Drive para escritorio, selecciona una carpeta privada existente llamada `DAW_PDF_TUTOR` dentro de Google Drive en macOS. Sustituye la ruta de ejemplo por la ruta real de esa carpeta:

```bash
python sincronizar_tutor.py --configurar "/ruta/a/DAW_PDF_TUTOR"
```

Actualizar y sincronizar los manuales:

```bash
python sincronizar_tutor.py
```

Verificar y sincronizar sin regenerar:

```bash
python sincronizar_tutor.py --solo-sincronizar
```

## Automatización local (macOS)

Instalar la programación diaria a las 07:30 y lanzar una prueba en segundo plano:

```bash
python automatizar_pipeline.py --instalar
```

Consultar el estado o ejecutar manualmente:

```bash
python automatizar_pipeline.py --estado
python automatizar_pipeline.py --ejecutar
```

Retirar la programación sin borrar los PDF ni sus respaldos:

```bash
python automatizar_pipeline.py --desinstalar
```

La primera ejecución procesa los originales y registra sus huellas. Las siguientes, si no han cambiado, verifican las copias existentes sin regenerar ni crear respaldos innecesarios. No debe ejecutarse simultáneamente otro lanzador manual que modifique esas mismas salidas. El servicio requiere una sesión de macOS disponible y los permisos de acceso a las carpetas académicas y Drive. No requiere que VS Code permanezca abierto.

## Resultados del caso de uso

Pruebas efectuadas el 27 de diciembre de 2026:

| Indicador | Resultado |
| --- | ---: |
| Asignaturas | 8 |
| Temas disponibles | 72 |
| PDF por categorías | 27 |
| Manuales consolidados | 8 |
| Páginas consolidadas | 1.601 |

Se ha verificado el procesamiento integral, la copia local en Google Drive y la ejecución del servicio en segundo plano en el Mac. La subida efectiva por Google Drive y la lectura de versiones futuras por el tutor deben verificarse de forma independiente.

## Integración futura con Canvas

Existe un prototipo local experimental que consulta el inventario de archivos mediante la API oficial de Canvas y compara documentos descargados con sus copias locales. Se han realizado pruebas técnicas de conexión, descarga de muestra e integración con el pipeline.

**La descarga recurrente desde Canvas no está activada.** Queda pendiente confirmar con la institución el uso autorizado, el mecanismo de autenticación y las condiciones de tratamiento de los materiales académicos. El código de prueba específico del campus y sus configuraciones se mantienen localmente.

Mientras tanto, la descarga de nuevos temas desde el campus es manual; todos los pasos posteriores del procesamiento local están automatizados.

## Privacidad y limitaciones

- El repositorio contiene código y documentación, no los documentos académicos originales, resultados generados, respaldos, credenciales ni datos personales.
- Las configuraciones locales (`.env` y `.env.*`), los registros y los entornos virtuales se excluyen del control de versiones.
- Los permisos de acceso a las carpetas y a Drive dependen del sistema y del usuario.
- La validación por páginas y SHA-256 no garantiza por sí sola la exactitud académica, la equivalencia semántica entre versiones ni que todos los materiales estén completos.
- La copia local en Drive no equivale a una confirmación de subida a la nube.
- La automatización no realiza evaluaciones, modifica calificaciones ni desbloquea contenidos del campus.

## Autor

**Casem Dev | Estudiante de DAW**

Proyecto de aprendizaje aplicado a la automatización documental, el desarrollo de software y la inteligencia artificial.

## Separación del código y los documentos académicos

El pipeline permite configurar la ubicación de los documentos
académicos mediante el archivo local `.env.daw_root`, que contiene
la ruta absoluta a la carpeta académica.

Esta configuración está excluida de Git. Si no existe, se conserva
la estructura original de carpetas.

La automatización diaria mediante launchd mantiene el horario
de las 07:30.
