# Arquitectura: Configurar entorno y API key

- **Especificación:** specs/01-configurar-entorno-api-key/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Proyecto nuevo. El repositorio solo contiene `README.md` y las skills de Claude Code (`.claude/skills/`); no hay código de aplicación, `requirements.txt`, `.env`, ni estructura `src/`/`tests/`. Esta tarea crea esa base desde cero.

## 2. Arquitectura propuesta
Estructura de carpetas (confirmada con el usuario: `app.py` + paquete `src/`), pensada para que las fases 2-6 añadan módulos sin reestructurar:

```
customWebAgent/
├── app.py                  # Punto de entrada. Carga config, valida API key, luego (fases futuras) levanta Gradio.
├── requirements.txt        # Dependencias con versiones exactas (==).
├── .env.example            # Plantilla sin valores reales, versionada.
├── .env                     # Real, con OPENAI_API_KEY. NO versionado.
├── .gitignore
├── pytest.ini               # Registra el marker "integration" y lo excluye por defecto.
├── README.md                # Instrucciones de setup + límite de gasto en OpenAI.
├── src/
│   └── webagent/
│       ├── __init__.py
│       └── config.py        # load_config(): lee .env, valida OPENAI_API_KEY, lanza error claro si falta.
└── tests/
    ├── test_config.py       # Unit: valida que falte la key -> error claro (sin red).
    └── test_smoke_api.py    # Integration: llamada mínima real a OpenAI. Marcado @pytest.mark.integration.
```

Diagrama de arranque:

```mermaid
flowchart TD
    A[python app.py] --> B[src/webagent/config.py: load_config]
    B -->|.env presente y válido| C[Config lista: API key en memoria]
    B -->|falta OPENAI_API_KEY| D[sys.exit con mensaje claro]
    C --> E[Fases futuras: construir índice y UI Gradio]
```

**Componentes:**
- `src/webagent/config.py`: única responsabilidad de esta fase con lógica real. Usa `python-dotenv` para cargar `.env`, lee `OPENAI_API_KEY` de `os.environ`, y si falta lanza una excepción propia (`ConfigError` o similar) con mensaje claro ("Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key.").
- `app.py`: importa y ejecuta `load_config()` al arrancar; si falla, captura la excepción, imprime el mensaje y sale con código distinto de cero (`sys.exit(1)`). En esta fase no hace nada más (no levanta Gradio todavía; eso lo añade la tarjeta 6, que reemplazará el cuerpo de `app.py` para montar la UI sobre esta misma validación de config).
- `tests/test_config.py`: test unitario, sin red, que fuerza ausencia de `OPENAI_API_KEY` (usando `monkeypatch`) y verifica que `load_config()` lanza el error esperado con el mensaje claro.
- `tests/test_smoke_api.py`: marcado con `@pytest.mark.integration`; hace una llamada mínima real (p. ej. `client.models.list()` o una completion corta con `gpt-4o-mini`) y verifica que la respuesta llega sin error.
- `pytest.ini`: registra el marker `integration` (para no generar warnings) y agrega `-m "not integration"` por defecto en `addopts`, de modo que `pytest` a secas nunca llama a la API, y `pytest -m integration` sí.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `requirements.txt` | Crear con versiones exactas: llama-index, chromadb, gradio, openai, python-dotenv, pytest (y sus dependencias transitivas quedan resueltas por pip). | RF-01 |
| `.gitignore` | Crear, excluyendo `.env`, `venv/`/`.venv/`, `__pycache__/`, `.pytest_cache/`, caché local de Chroma si se genera en esta fase. | RF-02, RF-04 |
| `.env.example` | Crear con `OPENAI_API_KEY=` vacío, documentando la variable esperada. | RF-02 |
| `src/webagent/__init__.py`, `src/webagent/config.py` | Crear: carga `.env`, valida `OPENAI_API_KEY`, expone `load_config()`. | RF-02, RF-03 |
| `app.py` | Crear: punto de entrada que llama a `load_config()` y maneja el error de forma amigable. | RF-03 |
| `pytest.ini` | Crear: registra marker `integration`, `addopts = -m "not integration"`. | RF-05, RF-06 |
| `tests/test_config.py` | Crear: test unitario de `load_config()` sin key. | RF-03, RF-06 |
| `tests/test_smoke_api.py` | Crear: test de integración con llamada real a OpenAI. | RF-05 |
| `README.md` | Ampliar con pasos de setup (venv, instalación, `.env`) y el paso manual de límite de gasto en OpenAI. | RF-07 |

## 4. Datos e integraciones
- Única integración externa: API de OpenAI, usada solo por `tests/test_smoke_api.py` en esta fase.
- No hay persistencia de datos de negocio todavía (Chroma se introduce en la Fase 4, tarjeta 4).
- Variable de entorno `OPENAI_API_KEY` es el único dato de configuración sensible por ahora.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| `app.py` en la raíz + paquete `src/webagent/` para la lógica | Todo en `main.py` plano; paquete instalable con `pyproject.toml` | Confirmado con el usuario: evita reestructurar cuando la Fase 2/6 añadan carga de documentos, índice y UI Gradio sobre `app.py`. |
| Python 3.11 | 3.12; "la que tengas" | Confirmado con el usuario: compatibilidad probada con llama-index/chromadb/gradio. |
| Versiones exactas (`==`) en `requirements.txt` | Rangos `>=` | Confirmado con el usuario: reproducibilidad total en un venv limpio (CA-01), evita roturas por actualizaciones de librerías que cambian rápido (llama-index). |
| Marker `pytest.mark.integration` + `addopts = -m "not integration"` en `pytest.ini` | Carpetas separadas `tests/unit` y `tests/integration` sin markers | Confirmado con el usuario: permite que `pytest` a secas (CA-05) y `pytest -m integration` (CA-04) coexistan sin recordar rutas distintas, y es el mismo patrón que pide la tarjeta 8 ("toda la suite unitaria corre sin API key; la de integración se ejecuta aparte"). |
| Límite de gasto en OpenAI como paso manual documentado en README | Automatizarlo vía API de OpenAI | La API de OpenAI no expone esta configuración de forma programática para cuentas estándar; es una acción en el panel web, fuera del alcance del código. |

## 6. Riesgos
- Fijar versiones exactas obliga a actualizar `requirements.txt` manualmente cuando se quiera subir de versión una librería; se acepta a cambio de reproducibilidad.
- El test de integración incurre en un costo mínimo cada vez que se ejecuta explícitamente; debe evitarse en CI automática salvo que se decida lo contrario más adelante (fuera de alcance de esta tarea).
- Si en el futuro se agrega CI, habrá que decidir si el marker `integration` se excluye también ahí (probable) — no se decide en esta tarea.

## 7. Plan de implementación
1. Crear `.gitignore` y `.env.example`. *(CA-02)*
2. Crear `requirements.txt` con versiones exactas y verificar instalación en un venv limpio de Python 3.11. *(CA-01)*
3. Crear `src/webagent/config.py` con `load_config()` (carga `.env`, valida `OPENAI_API_KEY`, error claro si falta) y `src/webagent/__init__.py`. *(RF-02, RF-03)*
4. Crear `app.py` que invoca `load_config()` y sale con mensaje claro y código de error si falla. *(CA-03)*
5. Crear `pytest.ini` con el marker `integration` excluido por defecto. *(RF-06)*
6. Crear `tests/test_config.py` (unitario, sin red) y `tests/test_smoke_api.py` (integración, marcado). *(CA-04, CA-05)*
7. Verificar: `pytest` pasa sin `OPENAI_API_KEY` configurada; `pytest -m integration` con una key válida hace la llamada real y pasa. *(CA-04, CA-05)*
8. Ampliar `README.md` con los pasos de setup y la instrucción de fijar el límite de gasto en el panel de OpenAI. *(CA-06)*
