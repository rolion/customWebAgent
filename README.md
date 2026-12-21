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
4. Indexar los documentos (la primera vez **gasta crédito**):
   ```
   python app.py
   ```
   Verás cuántos chunks se añadieron, reutilizaron y borraron. Si falta `OPENAI_API_KEY` o falla el indexado, verás un mensaje de error y el programa terminará con código distinto de cero.
5. Ejecutar las pruebas:
   ```
   pytest                  # suite por defecto, sin API key ni costo
   pytest -m integration   # pruebas de integración; la de OpenAI requiere API key válida y gasta crédito mínimo
   ```

   La suite por defecto incluye una respuesta real de embeddings grabada en `tests/cassettes/`, que se reproduce sin API key ni costo. Para grabarla de nuevo (gasta crédito): `pytest tests/test_embeddings_recorded.py --record-mode=rewrite`. La grabación guarda los textos enviados: usa solo textos inventados.

## Evaluación del agente

`tests/golden_set.json` tiene 11 preguntas sobre `data/computer-history.pdf`, con la respuesta y las páginas esperadas (número impreso; la app cita el índice del PDF, que es uno más).

```
pip install -r requirements.txt -r requirements-eval.txt
playwright install chromium
pytest -m eval          # gasta crédito (agente gpt-4o-mini y juez de DeepEval gpt-4.1, unos US$ 0,35) y puede tardar unos 20 minutos
```

Usa un índice temporal con solo el libro (no toca `chroma_db/`) y comprueba:

- Que la página esperada se recupera y se cita en al menos 8 de las 10 preguntas con fuente.
- Que responde lo que dice el documento, contesta `No lo sé.` fuera de él y corrige la premisa falsa.
- Faithfulness, AnswerRelevancy y ContextualRecall de DeepEval: 0,7 o más en al menos 8 de 10.
- Tres preguntas de punta a punta en la UI, con Playwright.
- Que el costo promedio por pregunta no supere US$ 0,005.

`eval_report.json` (ignorado por git) guarda respuesta, fuentes, métricas, tokens y costo de cada pregunta. El costo es una estimación con los precios de `tests/eval/costs.py`; el del juez va aparte. Contrasta el total con el panel de uso de OpenAI (https://platform.openai.com/usage).

El modelo y el juez varían entre corridas: una pregunta límite puede cambiar de resultado.

## Documentos

Los documentos del agente van en `data/` (se admiten subcarpetas). El repositorio incluye un ejemplo inventado de cada formato y el libro que usa la evaluación. Git ignora todo lo demás que pongas en `data/`, para que tus documentos no se suban al repositorio.

`data/computer-history.pdf` es el capítulo 1, *Technology in Everyday Life and Business*, de OpenStax, publicado por LibreTexts con licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Se incluye sin cambios. Al estar en `data/`, la app también lo indexa al arrancar; bórralo de tu copia si no lo quieres.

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
- `embed_chunks()` (`src/webagent/embeddings.py`) usa `text-embedding-3-small` y **gasta crédito**: envía a OpenAI el nombre del archivo y el texto de cada chunk, nunca la ruta local. Por sí sola no guarda nada: de eso se encarga el índice.
- `CHUNK_SIZE` (512) y `CHUNK_OVERLAP` (50) se cambian en `.env`, en tokens. El overlap es un máximo en frases completas: puede ser 0 entre frases muy largas o párrafos separados por dos o más líneas en blanco.

## Índice vectorial

`python app.py` deja el índice de Chroma, en `chroma_db/`, igual que el contenido de `data/`:

- Solo pide embeddings de los chunks nuevos o modificados; sin cambios no gasta crédito.
- Borra los vectores de lo que ya no está en `data/`, incluido un archivo que no se pueda leer (se vuelve a pagar cuando se lea).
- Renombrar o mover un archivo dentro de `data/`, o cambiar `CHUNK_SIZE` o `CHUNK_OVERLAP`, vuelve a embeber lo afectado.
- `chroma_db/` guarda el texto de tus documentos, solo en tu equipo; git lo ignora. Para rehacerlo desde cero, borra la carpeta.
- No ejecutes dos indexados a la vez.

Desde código, `sync_index()` (`src/webagent/index.py`) devuelve un `VectorStoreIndex` listo para consultar:

```python
retriever = sync_index().index.as_retriever(similarity_top_k=8)
```

Chroma funciona dentro de la aplicación: no hace falta Docker ni contratar un servicio.

## Preguntas

```python
from src.webagent.engine import Conversation
from src.webagent.index import sync_index

conversation = Conversation(sync_index().index)  # una por persona
conversation.ask("¿Cuánto cuesta el capuchino?")
# {"respuesta": "...", "fuentes": ["ejemplo.csv", ...]}
conversation.reset()
```

- `ask()` **gasta crédito**: envía a OpenAI la pregunta, el historial reciente y el texto y nombre de archivo de los chunks, nunca la ruta local.
- Responde con `gpt-4o-mini` usando solo los documentos. Si no está en ellos: `No lo sé.` y `fuentes` vacía. El modelo puede equivocarse: comprueba las fuentes.
- `fuentes` son los archivos (y páginas) entregados al modelo, aunque no haya usado todos.
- Recuerda los últimos 5 turnos y reformula las repreguntas (una llamada más).
- `TOP_K` (8) se cambia en `.env`.
- Si mueves la carpeta del proyecto, las fuentes muestran solo el nombre del archivo hasta que borres `chroma_db/` y vuelvas a indexar.
- Los errores de OpenAI llegan como excepción a quien llama. No actives los logs en `DEBUG`: LlamaIndex escribe en ellos el texto de tus documentos.

### Límite de gasto en OpenAI

Antes de usar tu API key, configura un límite de gasto (hard limit) en el panel de OpenAI, en **Settings → Billing → Limits** (https://platform.openai.com/settings/organization/limits), para evitar cargos inesperados. Esta configuración es manual y no se automatiza desde este proyecto.

## Chat

`python app.py` abre el chat en la dirección local que imprime (normalmente http://127.0.0.1:7860). Solo escucha en tu máquina.

Antes de abrirlo actualiza el índice (ver arriba) y responde con el motor de preguntas. **Cada pregunta gasta crédito** (una llamada más si es una repregunta).

- El panel "Documentos" permite subir archivos (ver abajo).
- El motor recuerda lo que se ve en el chat (hasta 5 turnos): limpiar, deshacer o reintentar también lo borra de su memoria. Cada pestaña tiene su conversación.
- Si el motor falla, el chat muestra un aviso y la consola solo el tipo de error.

## Subir documentos

En el panel "Documentos" del chat se suben uno o varios archivos PDF, TXT, DOCX o CSV. Cada uno se guarda en `data/`, se indexa y se puede preguntar sobre él sin reiniciar. **Subir un archivo gasta crédito** (solo sus embeddings).

- Límite por archivo: 10 MB, que se cambia con `MAX_UPLOAD_MB` en `.env`.
- Se rechazan los formatos no soportados, los archivos sin texto y los nombres no válidos.
- Un contenido idéntico a un documento existente se rechaza, aunque tenga otro nombre.
- Si el nombre ya existe con otro contenido, se guardan ambos: `informe (2).pdf`.
- Gradio puede quitar símbolos de un nombre o recortarlo si es muy largo; el aviso muestra con qué nombre quedó.
- Para quitar un documento, bórralo de `data/` y reinicia la app.

## Idioma

El idioma se elige en la propia web: **Configuración** (al pie de la página) → **Idioma**. No hay variable en `.env`.

- Con un idioma elegido, las respuestas de la IA salen en ese idioma, aunque preguntes o tus documentos estén en otro. También `No lo sé.`, la lista de fuentes y los avisos y errores del chat.
- Sin elegirlo no cambia nada: la IA responde en el idioma de la pregunta y los mensajes fijos salen en español, aunque Gradio muestre sus botones en el idioma del navegador.
- La elección dura lo que la pestaña: al recargar la página, Gradio vuelve al idioma del navegador. Las respuestas anteriores no se traducen.
- Si quieres el idioma en el que ya se ve la web (el del navegador), elige otro y vuelve a él: seleccionar el que ya está marcado no cuenta como elección.
- Los textos propios de la app (título y textos de ayuda del chat) y los del panel de subida de documentos siguen en español.
