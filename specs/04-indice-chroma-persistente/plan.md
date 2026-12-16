# Plan: Índice vectorial persistente en Chroma

Rama: `feat/04-indice-chroma-persistente`. En cada tarea: prueba que falla, implementación, suite completa y commit.

Línea base: 141 pruebas pasan, 3 de integración excluidas.

## Tareas

- [x] **T1. Dependencia y exclusión del índice**
  - Archivos: `requirements.txt`, `.gitignore`.
  - Pruebas: CP-40, CP-42.
  - Cubre: RF-01 y requisitos no funcionales.
- [x] **T2. Identificadores estables y primera indexación**
  - Archivos: `src/webagent/index.py`, `tests/index_factory.py` (modelo falso y carpetas temporales), `tests/test_index.py`.
  - Pruebas: CP-01 a CP-05, CP-08, CP-10.
  - Cubre: CA-01.
- [x] **T3. Reutilizar, añadir y borrar**
  - Archivos: `src/webagent/index.py`, `tests/test_index.py`.
  - Pruebas: CP-06, CP-07, CP-09, CP-11 a CP-20.
  - Cubre: CA-02 a CA-06.
- [x] **T4. Fallos sin perder vectores**
  - Archivos: `src/webagent/index.py`, `tests/test_index.py`.
  - Pruebas: CP-29 a CP-32, CP-39.
  - Cubre: CA-10.
- [x] **T5. Índice de consulta**
  - Archivos: `src/webagent/index.py`, `tests/test_index.py`, `tests/test_index_recorded.py` y su cassette.
  - Pruebas: CP-21 a CP-25, CP-38.
  - Cubre: CA-07, CA-08.
  - Grabar el cassette usa la API key y gasta crédito mínimo, solo con textos inventados.
- [ ] **T6. Arranque de la app y README**
  - Archivos: `app.py`, `tests/test_app.py`, `README.md`.
  - Pruebas: CP-26, CP-28, CP-33 a CP-37, CP-41.
  - Cubre: CA-09, CA-11.
- [ ] **T7. Verificación final**
  - Suite completa y CP-27: `python app.py` dos veces con los archivos de ejemplo (gasta crédito mínimo).
  - Tabla de criterios de aceptación y revisión con `qa`.

## Cobertura

| Criterio | Tarea |
|----------|-------|
| CA-01 | T2 |
| CA-02 a CA-06 | T3 |
| CA-07, CA-08 | T5 |
| CA-09, CA-11 | T6, T7 |
| CA-10 | T4 |
