# Arquitectura: Interfaz de chat en Gradio

- **Especificación:** [spec.md](spec.md)
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `app.py`: `main()` solo llama a `load_config()` y sale con código 1 si falta la API key. No hay interfaz.
- `src/webagent/config.py`: `load_config()` y `ConfigError`.
- `tests/test_app.py`: `test_main_continua_si_la_api_key_esta_configurada` llama a `app.main()` directamente.
- `gradio==6.33.1` instalado; `pytest` da 5 pruebas en verde y 1 de integración excluida.

## 2. Arquitectura propuesta
```mermaid
flowchart LR
    U[Navegador] --> UI["ui.py: build_ui(ask)"]
    A["app.py: main()"] --> C[config.load_config]
    A --> UI
    A -. "1 línea de import" .-> F["fake_engine.ask"]
    UI -->|"ask(pregunta)"| F
    F -.->|se reemplaza| R["motor real (tarjeta 5)"]
```

- **`fake_engine.ask`**: cumple el contrato; `/sinfuentes` y `/error` como disparadores.
- **`ui.py`**:
  - `responder(pregunta, ask) -> str | list[str]`: función pura que recorta la entrada, llama al motor, valida el contrato, da formato a las fuentes (sin duplicados y con Markdown escapado) y convierte cualquier excepción en el mensaje amigable, registrándola con `logging`.
  - `build_ui(ask)`: arma el `gr.ChatInterface` y rechaza preguntas vacías o de más de 2000 caracteres con el parámetro `validator` (`gr.validate`).
- **`app.py`**: valida la configuración y lanza `build_ui(ask).launch(server_name="127.0.0.1", share=False)`.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/fake_engine.py` (nuevo) | Motor falso | RF-07 |
| `src/webagent/ui.py` (nuevo) | `responder` y `build_ui` | RF-02 a RF-06, RF-10 |
| `app.py` | Importar `ask`, construir y lanzar la interfaz | RF-01, RF-08, RF-09 |
| `tests/test_app.py` | Sustituir `build_ui` en el test de arranque para que no levante un servidor | RF-09 |
| `tests/test_fake_engine.py`, `tests/test_ui.py` (nuevos) | Pruebas sin API ni servidor real | todos |
| `README.md` | Cómo abrir el chat y los disparadores | RF-01, RF-07 |

## 4. Datos e integraciones
Sin persistencia ni llamadas externas propias. Contrato del motor: `ask(pregunta: str) -> {"respuesta": str, "fuentes": list[str]}`.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Inyectar `ask` en `build_ui` | Importarlo dentro de `ui.py`; elegirlo por variable de entorno | El cambio de motor es una línea en `app.py` y los tests pasan un motor de prueba sin parches |
| Devolver el error como mensaje del asistente | `raise gr.Error` | Queda en el historial, no depende de `show_error` y se prueba como función pura |
| Fuentes en un segundo mensaje del asistente, justo debajo de la respuesta | En el mismo mensaje; `additional_outputs` en un panel aparte | Un Markdown o HTML a medias en la respuesta deformaba las fuentes (hallazgo de QA); así cada turno conserva las suyas |
| Sin streaming ni `save_history` | Activarlos | Fuera de alcance |

## 6. Riesgos
- **Pregunta vacía:** `ChatInterface` encadena eventos tras el envío. No está comprobado que un `validator` fallido detenga toda la cadena sin agregar un mensaje vacío; hay que verificarlo en el navegador. `responder` además no llama al motor con texto vacío o demasiado largo (cubre "reintentar" y la API `/chat`).
- **Tests de `main()`:** sin sustituir `build_ui`, el test existente quedaría bloqueado sirviendo la app.
- **Contrato del motor real:** si la tarjeta 5 devuelve un objeto en vez de un diccionario, se verá como error (CA-08); habrá que acordar el contrato allí.
- **Trabajo en paralelo:** las tarjetas 2 a 4 pueden tocar `README.md`; posible conflicto menor al fusionar.

## 7. Plan de implementación
1. `fake_engine.py` con sus pruebas (CA-09).
2. `responder` con sus pruebas (CA-02, CA-03, CA-05 a CA-08, CA-12).
3. `build_ui` y el validador de vacíos y longitud (CA-04, CA-05, CA-12).
4. Conectar en `app.py` y ajustar `test_app.py` (CA-01, CA-10, CA-11).
5. README y verificación manual en el navegador (CA-01 a CA-07).
