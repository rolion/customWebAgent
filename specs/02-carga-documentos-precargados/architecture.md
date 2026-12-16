# Arquitectura: Carga de documentos precargados

- **Especificación:** specs/02-carga-documentos-precargados/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `app.py` solo llama a `load_config()` y sale con error si falta la API key.
- `src/webagent/config.py` es el único módulo con lógica.
- `tests/` se ejecuta con `pytest.ini` (`pythonpath = .`, integración excluida por defecto).
- `requirements.txt` fija `llama-index==0.14.26`. No existe `data/`.

Comprobado en PyPI y en el código de LlamaIndex (rama `main`, no la versión 0.14.26 exacta):
- `llama-index` 0.14.26 **no** instala `llama-index-readers-file`. Sin él, PDF y DOCX se leen como texto plano (basura) con solo un aviso.
- `SimpleDirectoryReader` lanza `ValueError` si la carpeta está vacía o no existe.
- Las extensiones desconocidas **no** se ignoran: se leen como texto.
- Con `raise_on_error=False` los fallos de lectura se imprimen con `print`, no como warning.
- El texto se decodifica por defecto con `errors="ignore"`, que pierde caracteres en silencio.

Por eso no basta con llamar a `SimpleDirectoryReader(data_dir)`: hace falta una capa de filtrado y manejo de errores.

## 2. Arquitectura propuesta
Un módulo nuevo, `src/webagent/documents.py`, independiente de `config.py` (no necesita API key):

```python
load_documents(data_dir: Path | str = DEFAULT_DATA_DIR) -> list[Document]
```

```mermaid
flowchart TD
    A[load_documents] --> B{¿existe la carpeta?}
    B -->|no existe o es un archivo| W0[warning] --> Z[lista vacía]
    B -->|sí| C[recorrer recursivamente, sin ocultos, en orden]
    C --> D{¿extensión soportada?}
    D -->|no| W1[warning, omitir]
    D -->|sí| E[SimpleDirectoryReader con ese solo archivo]
    E -->|falla| W2[warning, omitir]
    E --> F[descartar documentos sin texto]
    F -->|no queda ninguno| W3[warning, omitir]
    F --> G[acumular]
```

- Un lector por archivo (`input_files=[ruta]`, `raise_on_error=True`, `encoding="utf-8-sig"`, `errors="strict"`): permite atribuir cada fallo a su archivo.
- Se captura `Exception` por archivo, dejando pasar `ImportError`.
- `documents.py` importa al cargarse los lectores que usa (`llama_index.readers.file`, `docx2txt`). Así, si falta una librería, el fallo es un `ImportError` visible y nunca se lee un PDF o DOCX como texto plano.
- CSV se lee con un lector propio en UTF-8 (vía `file_extractor`), que conserva la fila de encabezado. Un CSV con solo separadores y espacios se considera sin texto.
- El filtro de ocultos mira solo la ruta **relativa** a la carpeta indicada (un worktree vive bajo `.claude/`).
- TXT usa `encoding="utf-8-sig"` y `errors="strict"`; el lector CSV propio abre el archivo en UTF-8.
- Los warnings usan `logging.getLogger(__name__).warning`, con la ruta del archivo.
- `DEFAULT_DATA_DIR` se resuelve desde la ubicación del módulo, no desde el directorio actual.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/documents.py` | Nuevo: `load_documents()` | RF-01 a RF-06 |
| `data/ejemplo.{pdf,txt,docx,csv}` | Nuevos, contenido inventado | RF-07 |
| `requirements.txt` | Añadir `llama-index-readers-file`, `docx2txt`, `pypdf` y `cryptography` con `==`; la versión exacta se elige al instalar, compatible con `llama-index-core` 0.14.26 | RF-01 |
| `tests/test_documents.py` | Nuevo: pruebas unitarias con `tmp_path` y con `data/` | Todos |
| `README.md` | Nota sobre `data/`, formatos y UTF-8 | RF-07 |

`app.py` y `config.py` no cambian.

## 4. Datos e integraciones
Solo lectura de archivos locales. Sin red ni persistencia. La tarjeta 3 consumirá la lista de `Document`.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Lista blanca de extensiones propia, sin distinguir mayúsculas | `required_exts` de LlamaIndex | `required_exts` distingue mayúsculas y omite sin warning. |
| Un `SimpleDirectoryReader` por archivo | Un lector para toda la carpeta | El lector único no avisa con `logging` ni maneja carpetas vacías. |
| `logging` para los avisos | `warnings.warn` | Es lo habitual en aplicaciones y se prueba con `caplog`. |
| Decodificación estricta UTF-8 en TXT y CSV | Valor por defecto (`ignore`) | Evita corromper acentos sin avisar. |
| Lector CSV propio en UTF-8 | `PandasCSVReader` (por defecto), `CSVReader` | El de por defecto descarta los nombres de columna; `CSVReader` 0.8.0 abre con la codificación del sistema y corrompe los acentos en Windows. |
| Sin clase propia: una función | Clase `DocumentLoader` | No hay estado ni variantes que lo justifiquen. |

## 6. Riesgos
- El comportamiento de LlamaIndex se comprobó en `main`; las pruebas deben confirmarlo con las versiones instaladas.
- Los lectores de PDF y CSV añaden dependencias (`pypdf`, `pandas`).
- El warning de "falta el paquete lector" no rompe nada: la prueba de CA-01 debe verificar el texto real del PDF y del DOCX, no solo que no esté vacío.
- Los archivos temporales de Word (`~$...docx`) generarán un warning; es aceptable.
- La máquina de desarrollo tiene Python 3.12 y no 3.11; el README ya admite 3.12.

## 7. Plan de implementación
1. Añadir las dependencias e instalarlas en un venv. *(CA-01)*
2. Crear los ejemplos en `data/`. *(CA-09)*
3. Escribir las pruebas de `tests/test_documents.py`. *(CA-01 a CA-11)*
4. Implementar `src/webagent/documents.py` hasta que pasen. *(CA-01 a CA-08, CA-10, CA-11)*
5. Ejecutar toda la suite y actualizar el README.
