# Plan de implementación: Carga de documentos precargados

Rama: `feat/02-carga-documentos-precargados`, creada sobre `spec/02-carga-documentos-precargados` (PR #3).

## Tareas

- [x] **T1. Dependencias.** Crear un `.venv`, instalar `requirements.txt`, añadir `llama-index-readers-file` y `docx2txt` con `==` (versiones compatibles con `llama-index-core` 0.14.26).
  - Archivos: `requirements.txt`
  - Pruebas: la suite actual sigue pasando.
  - Cubre: base de CA-01.
- [x] **T2. Carpeta y formatos.** `load_documents()` con recorrido recursivo ordenado, ocultos relativos a la carpeta, lista de extensiones, lectura de los cuatro formatos y `file_name`. Carpeta vacía, inexistente o archivo.
  - Archivos: `src/webagent/documents.py`, `tests/test_documents.py`, `tests/document_factory.py` (genera PDF y DOCX de prueba, sin dependencias nuevas)
  - Casos: CP-01, 02, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 29, 30, 31, 32, 33, 34, 38
  - Cubre: CA-01, 02, 03, 04, 07, 08, 10, 11.
- [x] **T3. Archivos omitidos.** Warnings para no soportados, corruptos, vacíos, sin texto y no UTF-8.
  - Archivos: `src/webagent/documents.py`, `tests/test_documents.py`
  - Casos: CP-03, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
  - Cubre: CA-05, 06.
- [x] **T4. Librerías ausentes.** Fallo visible con `ImportError` si falta un lector.
  - Archivos: `src/webagent/documents.py`, `tests/test_documents.py`
  - Casos: CP-04, 05
  - Cubre: sección 9 de la spec.
- [ ] **T5. Ejemplos y documentación.** Un documento inventado de cada formato en `data/`, nota en el README y verificación en un venv limpio.
  - Archivos: `data/ejemplo.{pdf,txt,docx,csv}`, `README.md`, `.gitattributes` (PDF y DOCX como binarios), `tests/test_documents.py`
  - Casos: CP-35 (marcado `integration`, y comprobado en venv limpio), CP-36, CP-37
  - Cubre: CA-09.

Cada tarea: prueba que falla, implementación mínima, suite completa, commit.

## Notas
- Instalar dependencias descarga paquetes de PyPI dentro de `.venv` (no se toca el Python global).
- El equipo tiene Python 3.12 (no 3.11), que el README admite.
- `.gitattributes` no estaba en la arquitectura: evita que Git altere los finales de línea de los ejemplos binarios.
