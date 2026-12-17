# Plan de implementación: Subir documentos desde la web

- **Especificación:** [spec.md](spec.md)
- **Rama:** `feat/07-subir-documentos`, desde `main`
- **Pruebas:** `pytest` con modelos falsos y carpetas temporales. No hay linter en el proyecto.
- **Línea base (2026-12-16):** 353 pasan, 7 de integración excluidas.

## Tareas

- [x] **1. Límite de tamaño**
  - Archivos: `config.py`, `test_config.py`
  - `load_upload_config()` con `MAX_UPLOAD_MB` (vacío = 10).
  - Casos: CP-24 (carga), CP-30, CP-31. Criterios: CA-06, CA-08.
- [x] **2. Indexar un solo archivo**
  - Archivos: `documents.py`, `index.py`, `test_index.py`
  - `add_file()`: mismos ids que `sync_index`, por lotes, borra los restos de la misma ruta y deshace si falla.
  - Casos: CP-16 a CP-21, CP-49. Criterios: CA-03, CA-04, CA-13.
- [x] **3. Validar la subida**
  - Archivos: `uploads.py` (nuevo), `test_uploads.py` (nuevo)
  - Nombre, formato, tamaño y duplicados, en ese orden.
  - Casos: CP-04, CP-22, CP-23, CP-24 (tamaños), CP-25, CP-29, CP-37 a CP-39. Criterios: CA-05 a CA-07, CA-10.
- [x] **4. Guardar, indexar y deshacer**
  - Archivos: `uploads.py`, `test_uploads.py`
  - Sufijo, copia a `data/`, indexado, limpieza, resultado por archivo y una subida a la vez.
  - Casos: CP-01, CP-02, CP-05, CP-27, CP-28, CP-33 a CP-35, CP-40 a CP-48, CP-50, CP-51. Criterios: CA-01, CA-07, CA-09, CA-11 a CA-13.
- [x] **5. Panel de subida**
  - Archivos: `ui.py`, `test_ui.py`, `test_ui_app.py`
  - `build_ui(ask, subir=None, limite_mb=10)`, mensajes del diseño y nombres literales.
  - Casos: CP-06 a CP-09. Criterios: CA-01, CA-12.
- [x] **6. Conectar en `app.py`**
  - Archivos: `app.py`, `test_app.py`
  - Validar el límite antes de indexar; conectar la subida con las carpetas reales.
  - Casos: CP-11 a CP-14, CP-32. Criterios: CA-02, CA-08.
- [x] **7. Documentación y comprobación final**
  - Archivos: `README.md`, `.env.example`
  - Comprobación transversal de `test-cases.md`: sin API key, sin tocar `data/` ni `chroma_db/` reales, `requirements.txt` igual.

## Casos en el navegador (con modelos falsos, fuera de `pytest`)
CP-03, CP-15, CP-26, CP-36 y CP-52: al verificar. CP-10 (visual): lo revisa `qa`.
