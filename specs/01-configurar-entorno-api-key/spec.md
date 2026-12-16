# Especificación: Configurar entorno y API key

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/sBXq3GXt/1-1-configurar-entorno-y-api-key (tarjeta "[Fase 1] 1. Configurar entorno y API key", tablero "My Web Agent")

## 1. Descripción
"My Web Agent" es un agente de preguntas y respuestas (RAG) sobre documentos propios, construido con LlamaIndex, ChromaDB, OpenAI y una interfaz Gradio. Esta tarea es la Fase 1 del proyecto: deja listo el entorno de desarrollo base (repositorio, entorno virtual, dependencias, configuración de la API key de OpenAI y arnés de pruebas) para que las fases siguientes (carga de documentos, chunking/embeddings, índice en Chroma, motor de preguntas y UI de chat) puedan construirse sobre una base común sin tener que reconfigurar nada.

No depende de ninguna otra tarea y bloquea a todas las demás del proyecto.

## 2. Resultado esperado
Cualquier persona que clone el repositorio puede:
- Crear un entorno virtual e instalar todas las dependencias del proyecto con un solo comando, sin errores.
- Configurar su propia `OPENAI_API_KEY` en un archivo `.env` local que nunca se sube al repositorio.
- Arrancar la aplicación y, si falta la API key, recibir un mensaje de error claro en vez de un fallo críptico.
- Ejecutar `pytest` y ver la suite (vacía de lógica de negocio, pero funcional) pasar sin necesidad de API key ni de gastar crédito de OpenAI.
- Ejecutar aparte una prueba de humo que sí llama a la API real de OpenAI para confirmar que la cuenta y la key funcionan.

## 3. Alcance
**Incluye:**
- Estructura inicial del repositorio (`app.py`, paquete `src/`, `tests/`).
- Entorno virtual de Python 3.11 y `requirements.txt` con versiones exactas.
- Carga de variables de entorno desde `.env` mediante `python-dotenv`.
- Validación de `OPENAI_API_KEY` al iniciar la app, con error claro si falta.
- `.gitignore` que excluye `.env` y artefactos de entorno (venv, cachés, etc.).
- Configuración de `pytest` con un marker `integration` excluido por defecto.
- Un test de humo de integración que llama una vez a la API de OpenAI.
- Instrucción documentada (README o similar) para configurar un límite de gasto en el panel de OpenAI.

**No incluye:**
- Lógica de carga de documentos, chunking, embeddings, índice vectorial, motor de preguntas o interfaz de chat (fases 2 a 6, tarjetas 2-8).
- Despliegue (Hugging Face Spaces u otro), que es opcional y pertenece a la Fase 6 (tarjeta 8).
- Automatizar la configuración del límite de gasto en OpenAI: es una acción manual en el panel web de OpenAI, fuera del alcance de lo que el código puede hacer.

## 4. Usuarios y casos de uso
- **Persona desarrolladora (única usuaria de esta tarea):** clona el repo, crea el entorno, instala dependencias, configura su `.env` y verifica que el entorno quedó listo antes de empezar la Fase 2.

Esta tarea no tiene usuario final de la aplicación ni interfaz: es infraestructura de desarrollo.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | Proveer un `requirements.txt` con versiones exactas de llama-index, chromadb, gradio, openai, python-dotenv y pytest, instalable en un venv limpio de Python 3.11. | Alta |
| RF-02 | Cargar `OPENAI_API_KEY` (y demás configuración) desde un archivo `.env` mediante `python-dotenv`, sin que ninguna key quede escrita en el código ni en el repositorio. | Alta |
| RF-03 | Validar al iniciar la app que `OPENAI_API_KEY` esté presente y detener la ejecución con un mensaje de error claro si falta. | Alta |
| RF-04 | Excluir `.env` y artefactos de entorno del control de versiones mediante `.gitignore`. | Alta |
| RF-05 | Proveer un test de humo que haga una llamada mínima real a la API de OpenAI, marcado como test de integración y excluido de la ejecución normal de `pytest`. | Alta |
| RF-06 | Dejar `pytest` configurado para que corra y pase en el proyecto vacío (sin tests de integración) sin requerir `OPENAI_API_KEY`. | Alta |
| RF-07 | Documentar el paso manual de configurar un límite de gasto en el panel de OpenAI. | Media |

## 6. Requisitos no funcionales
- **Reproducibilidad:** cualquier persona con Python 3.11 debe poder reproducir el entorno exacto a partir de `requirements.txt` (versiones fijadas con `==`).
- **Seguridad:** ninguna credencial debe quedar expuesta en el repositorio (ni en código, ni en `.env` versionado, ni en historial de commits nuevos).
- **Costo:** la suite de tests por defecto (`pytest`) no debe consumir crédito de la API de OpenAI; solo la prueba de integración explícita lo hace.
- **Claridad de errores:** el mensaje por falta de `OPENAI_API_KEY` debe indicar qué falta y cómo solucionarlo (crear `.env` a partir de un ejemplo), sin exponer un traceback interno como único mensaje.

## 7. Datos, entradas y salidas
- **Entrada:** archivo `.env` local (no versionado) con, al menos, la variable `OPENAI_API_KEY`.
- **Salida:** al ejecutar `app.py` sin `.env` o sin la variable, un mensaje de error en consola y salida con código distinto de cero. Con la variable presente, la app continúa su arranque (aunque en esta fase no haga nada más que confirmar que la configuración es válida).
- No hay persistencia de datos de negocio en esta tarea (se introduce desde la Fase 4).

## 8. Integraciones y dependencias
- **OpenAI API:** se usa solo para el test de humo de integración (una llamada mínima, p. ej. listar modelos o una completion corta).
- **Librerías:** llama-index, chromadb, gradio, openai, python-dotenv, pytest (se instalan en esta fase pero, salvo openai en el test de humo, no se usan funcionalmente todavía).
- **Panel de OpenAI:** configuración manual de límite de gasto (fuera del código).

## 9. Errores y casos límite
- `OPENAI_API_KEY` ausente del `.env` → la app falla al iniciar con mensaje claro (RF-03).
- `OPENAI_API_KEY` presente pero inválida o sin crédito → el test de integración falla con el error que devuelva la API; no se enmascara.
- `.env` ausente por completo (ni siquiera el archivo) → mismo comportamiento que variable ausente: error claro, no traceback crudo.
- Alguien ejecuta `pytest` sin key configurada → la suite por defecto debe pasar igual, porque el test de integración está excluido por el marker.
- Alguien ejecuta `pytest -m integration` sin key → ese test sí debe fallar de forma explicable (error de autenticación de OpenAI), no con un error de configuración de pytest.

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | un venv limpio de Python 3.11 | se ejecuta `pip install -r requirements.txt` | la instalación termina sin errores |
| CA-02 | RF-02, RF-04 | el repositorio clonado | se revisa el control de versiones | `.env` aparece en `.gitignore` y ninguna API key aparece en ningún archivo versionado |
| CA-03 | RF-03 | no existe `OPENAI_API_KEY` en el entorno ni en `.env` | se ejecuta `app.py` | la app termina con un mensaje de error claro indicando que falta `OPENAI_API_KEY` y cómo configurarla, y con código de salida distinto de cero |
| CA-04 | RF-05 | `OPENAI_API_KEY` válida configurada | se ejecuta `pytest -m integration` | el test de humo hace una llamada mínima a la API de OpenAI y recibe una respuesta exitosa |
| CA-05 | RF-06 | el proyecto en su estado de esta fase (sin lógica de negocio aún) y sin `OPENAI_API_KEY` configurada | se ejecuta `pytest` (sin filtros) | la suite corre y pasa, sin llamar a la API de OpenAI |
| CA-06 | RF-07 | el README del proyecto | se revisa la sección de configuración inicial | incluye instrucciones para fijar un límite de gasto en el panel de OpenAI |

## 11. Supuestos
- La persona que configura el entorno tiene acceso a una cuenta de OpenAI con una API key propia; crear esa cuenta/key está fuera del alcance de esta tarea.
- Python 3.11 ya está instalado en la máquina de desarrollo (no se automatiza su instalación).
- El repositorio se aloja en Git/GitHub; "crear repo" se interpreta como dejarlo listo localmente con `git init` si aún no existe uno (no se asume un proveedor remoto específico).
- El test de humo de integración puede incurrir en un costo mínimo (una llamada a la API); se acepta como parte del flujo de verificación manual, no de CI por defecto.

## 12. Preguntas abiertas
Ninguna pendiente: las decisiones de estructura de carpetas, versión de Python, pinning de dependencias y organización de tests fueron resueltas con el usuario y quedan reflejadas en la arquitectura.
