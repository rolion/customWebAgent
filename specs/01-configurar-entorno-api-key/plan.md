# Plan de implementación: Configurar entorno y API key

- **Especificación:** specs/01-configurar-entorno-api-key/spec.md
- **Arquitectura:** specs/01-configurar-entorno-api-key/architecture.md
- **Rama:** `feat/configurar-entorno-api-key`

## Desviación acordada con el usuario
La arquitectura pide Python 3.11, pero esta máquina solo tiene Python 3.12 instalado (no hay 3.11 disponible vía `python`/`py`). Con aprobación del usuario, el venv se crea con Python 3.12 (`.venv`, ya excluido en `.gitignore`). El resto de la arquitectura (estructura, `requirements.txt` con versiones exactas, `pytest.ini`, etc.) no cambia.

## Tareas

**Estado: todas completas.**

### 1. `.env.example` ✅
- **Archivos:** `.env.example`
- **Contenido:** `OPENAI_API_KEY=` vacío, con comentario breve de qué va ahí.
- **Prueba:** no aplica (no es código ejecutable). Verificación manual: el archivo existe y no contiene ninguna key real.
- **Cubre:** RF-02 (parte de plantilla), CA-02.

(El `.gitignore` ya existe en el repo y ya excluye `.env`, `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/` — no requiere cambios. Se revisa en la tarea 7 que cubre caché de Chroma si aplica, pero esta fase no genera caché de Chroma.)

### 2. `requirements.txt` ✅
- **Archivos:** `requirements.txt`
- **Contenido:** versiones exactas (`==`) de `llama-index`, `chromadb`, `gradio`, `openai`, `python-dotenv`, `pytest`, resolviendo versiones compatibles entre sí disponibles para Python 3.12.
- **Prueba:** crear un venv limpio (`.venv`) e instalar con `pip install -r requirements.txt`; debe terminar sin errores.
- **Cubre:** RF-01, CA-01.

### 3. `src/webagent/config.py` + `src/webagent/__init__.py` ✅
- **Archivos:** `src/webagent/__init__.py`, `src/webagent/config.py`
- **Contenido:**
  - `ConfigError(Exception)`: error propio con mensaje claro.
  - `load_config()`: carga `.env` con `python-dotenv`, lee `OPENAI_API_KEY` de `os.environ`; si falta, lanza `ConfigError` con mensaje tipo "Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key."; si está presente, devuelve un objeto/namedtuple de config con la key.
- **Prueba:** `tests/test_config.py::test_load_config_sin_api_key_lanza_error_claro` — con `monkeypatch` que asegura que `OPENAI_API_KEY` no está en el entorno y que no hay `.env` real cargable, llama `load_config()` y verifica que lanza `ConfigError` con el mensaje esperado. Sin red.
- **Cubre:** RF-02, RF-03, CA-03 (parte de lógica), RF-06.

### 4. `app.py` ✅
- **Archivos:** `app.py`
- **Contenido:** punto de entrada que llama `load_config()`; si lanza `ConfigError`, imprime el mensaje en stderr y `sys.exit(1)`; si tiene éxito, confirma que la configuración es válida (sin levantar Gradio todavía, según alcance).
- **Prueba:** manual (CA-03 se verifica ejecutando `python app.py` sin `OPENAI_API_KEY` configurada y comprobando mensaje + código de salida). Opcionalmente un test unitario que invoque la función principal de `app.py` con `monkeypatch` simulando `ConfigError` y capturando `SystemExit`.
- **Cubre:** RF-03, CA-03.

### 5. `pytest.ini` ✅
- **Archivos:** `pytest.ini`
- **Contenido:** registra marker `integration`; `addopts = -m "not integration"`.
- **Prueba:** verificación en tarea 7.
- **Cubre:** RF-05, RF-06.

### 6. `tests/test_config.py` y `tests/test_smoke_api.py` ✅
- **Archivos:** `tests/test_config.py` (ya creado en tarea 3), `tests/test_smoke_api.py`
- **Contenido de `test_smoke_api.py`:** marcado `@pytest.mark.integration`; hace una llamada mínima real a OpenAI (`client.models.list()`) y verifica que responde sin error. Requiere `OPENAI_API_KEY` válida en el entorno de quien lo ejecute.
- **Prueba:** este archivo ES la prueba (CA-04). Se ejecuta en la tarea 7.
- **Cubre:** RF-05, CA-04, CA-05 (al quedar excluido de la corrida por defecto).

### 7. Verificación cruzada de tests ✅
- **Acción:** ejecutar `pytest` (sin filtros) sin `OPENAI_API_KEY` configurada → debe pasar sin llamar a la red (CA-05). Ejecutar `pytest -m integration` — si el usuario provee una `OPENAI_API_KEY` válida, debe pasar haciendo la llamada real (CA-04); si no se provee, se deja como verificación pendiente de que el usuario la corra con su propia key (dado que consume crédito real, no se ejecuta sin autorización explícita del usuario en el momento).
- **Cubre:** CA-04, CA-05.

### 8. `README.md` ✅
- **Archivos:** `README.md`
- **Contenido:** ampliar con sección de setup inicial: crear venv (`.venv`, Python 3.12 en esta máquina / 3.11 según arquitectura si está disponible), activar, `pip install -r requirements.txt`, copiar `.env.example` a `.env` y completar la key, cómo correr `pytest` y `pytest -m integration`, y el paso manual de fijar un límite de gasto en el panel de OpenAI (enlace a la sección de "Billing limits" de OpenAI).
- **Prueba:** no aplica (documentación). Verificación manual: revisar que la sección exista y sea clara (CA-06).
- **Cubre:** RF-07, CA-06.

## Cobertura de criterios de aceptación
| CA | Cubierto por tareas |
|----|----------------------|
| CA-01 | 2 |
| CA-02 | 1 |
| CA-03 | 3, 4 |
| CA-04 | 6, 7 |
| CA-05 | 5, 6, 7 |
| CA-06 | 8 |

## Nota sobre costo (RNF "Costo")
`pytest -m integration` consume crédito real de OpenAI. El usuario confirmó explícitamente y proveyó su propia `OPENAI_API_KEY` para ejecutar esta verificación una vez; se usó solo para crear el `.env` local (no versionado) y correr `pytest -m integration`, que pasó (CA-04).

## Nota adicional durante la ejecución
Al crear el `.env` real para verificar CA-04, se descubrió que `tests/test_config.py` dependía de `monkeypatch.chdir()` para aislarse de un `.env` real, pero `python-dotenv` busca `.env` subiendo desde la ubicación del módulo (`src/webagent/config.py`), no desde el directorio de trabajo. Se corrigió el test para mockear `load_dotenv()` directamente, manteniendo CA-06 (suite por defecto sin red) verificado de forma robusta.
