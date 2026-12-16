# Plan de implementación: Chunking y embeddings

- **Especificación:** specs/03-chunking-embeddings/spec.md
- **Rama:** `feat/03-chunking-embeddings` (parte de `spec/03-chunking-embeddings`)

Cada tarea: prueba que falla → código mínimo → toda la suite → commit.

## Tareas

- [x] **1. Configuración de chunking**
  - Archivos: `src/webagent/config.py` (`ChunkingConfig`, `load_chunking_config`, `SIZE_MARGIN = 5`), `tests/test_config.py`.
  - Casos: CP-32 a CP-39.
  - Criterios: CA-09, CA-10, CA-11.
- [x] **2. División en chunks**
  - Archivos: `src/webagent/chunking.py` (`split_documents`), `tests/test_chunking.py`.
  - Casos: CP-01 a CP-05, CP-07 a CP-16, CP-29 a CP-31.
  - Criterios: CA-01, CA-02, CA-03, CA-04, CA-08, CA-09.
- [x] **3. Embeddings**
  - Archivos: `src/webagent/embeddings.py` (`create_embed_model`, `embed_chunks`), `tests/test_embeddings.py`, `requirements.txt` (`llama-index-embeddings-openai==0.8.0`).
  - Casos: CP-06, CP-17 a CP-25, CP-27, CP-28, CP-42 a CP-44.
  - Criterios: CA-05, CA-06, CA-07, CA-08, CA-13.
- [ ] **4. Sin clave ni red, integración y documentación**
  - Archivos: `tests/test_offline.py`, `tests/test_smoke_api.py` (prueba `integration`), `.env.example`, `README.md`.
  - Casos: CP-26, CP-40, CP-41, CP-45.
  - Criterios: CA-07, CA-12.

## Verificación
- `pytest` completo en un venv nuevo instalado desde `requirements.txt` (CP-45).
- CP-26 llama a la API real: queda escrita, pero solo se ejecuta si hay `OPENAI_API_KEY` y lo autorizas.
- El proyecto no tiene linter configurado.
