# Custom Web Agents

Skills de Claude Code para pasar de un requerimiento a una implementación.

```
requerimiento -> /planner -> specs/<nombre>/{spec,architecture,test-cases}.md -> /designer -> design.md + ui_mock.py -> /create-pr -> PR en GitHub -> /engineer -> plan.md + código -> /qa
```

- `/planner <link de Trello | documento | descripción>`: analiza, pregunta, escribe la especificación y analiza la arquitectura.
- `/designer <ruta a spec.md>`: diseña la interfaz en Gradio. El planner lo invoca al aprobarse la especificación.
- `/create-pr <specs/nombre>`: crea el PR con los documentos aprobados. El planner lo invoca al final.
- `/engineer <specs/nombre>`: planifica e implementa la especificación aprobada, con pruebas, Clean Code y SOLID. El planner lo invoca directamente después de la aprobación y el PR.
- `/qa <specs/nombre>`: code review, verificación de requerimientos, pruebas y revisión visual, en un contexto aislado. El engineer lo invoca al terminar.
- `/qa-plan <specs/nombre>`: matriz de casos de prueba, en un contexto aislado. El planner lo invoca antes de la aprobación.

Los links de Trello requieren el conector de Trello.

## Configuración inicial del entorno

1. Crear y activar un entorno virtual con Python 3.11 (o 3.12 si no tienes 3.11 instalado):
   ```
   python -m venv .venv
   .venv\Scripts\activate      # Windows
   source .venv/bin/activate   # macOS/Linux
   ```
2. Instalar las dependencias:
   ```
   pip install -r requirements.txt
   ```
3. Copiar `.env.example` a `.env` y completar tu propia `OPENAI_API_KEY`:
   ```
   cp .env.example .env
   ```
   `.env` no se versiona (está en `.gitignore`); nunca subas tu API key al repositorio.
4. Verificar que el entorno quedó listo:
   ```
   python app.py
   ```
   Si falta `OPENAI_API_KEY`, verás un mensaje de error claro y el programa terminará con código distinto de cero.
5. Ejecutar las pruebas:
   ```
   pytest                  # suite por defecto, sin API key ni costo
   pytest -m integration   # pruebas de integración; la de OpenAI requiere API key válida y gasta crédito mínimo
   ```

   La suite por defecto incluye una respuesta real de embeddings grabada en `tests/cassettes/`, que se reproduce sin API key ni costo. Para grabarla de nuevo (gasta crédito): `pytest tests/test_embeddings_recorded.py --record-mode=rewrite`. La grabación guarda los textos enviados: usa solo textos inventados.

## Documentos

Los documentos del agente van en `data/` (se admiten subcarpetas). El repositorio incluye un ejemplo inventado de cada formato. Git ignora todo lo demás que pongas en `data/`, para que tus documentos no se suban al repositorio.

- Formatos: PDF, TXT, DOCX y CSV.
- TXT y CSV deben estar en UTF-8.
- Se omiten con un aviso los demás formatos y los archivos dañados, sin texto o escaneados (no hay OCR).
- Los archivos ocultos (que empiezan con `.`) se ignoran.

Se cargan con `load_documents()` de `src/webagent/documents.py`, que no requiere API key.

## Chunks y embeddings

```python
chunks = embed_chunks(split_documents(load_documents()))
```

- `split_documents()` (`src/webagent/chunking.py`) divide los documentos y no requiere API key.
- `embed_chunks()` (`src/webagent/embeddings.py`) usa `text-embedding-3-small` y **gasta crédito**: envía a OpenAI el nombre del archivo y el texto de cada chunk, nunca la ruta local. Por ahora no se guardan, así que cada ejecución los recalcula.
- `CHUNK_SIZE` (512) y `CHUNK_OVERLAP` (50) se cambian en `.env`, en tokens. El overlap es un máximo en frases completas: puede ser 0 entre frases muy largas o párrafos separados por dos o más líneas en blanco.

### Límite de gasto en OpenAI

Antes de usar tu API key, configura un límite de gasto (hard limit) en el panel de OpenAI, en **Settings → Billing → Limits** (https://platform.openai.com/settings/organization/limits), para evitar cargos inesperados. Esta configuración es manual y no se automatiza desde este proyecto.
