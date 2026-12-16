---
name: engineer
description: Implementa una especificación aprobada. Crea un plan de implementación, lo ejecuta con pruebas y código limpio (Clean Code, SOLID) y verifica los criterios de aceptación. Usar cuando el usuario pida implementar, programar o construir una especificación.
argument-hint: "[carpeta specs/<nombre>]"
---

# Engineer

Implementa lo que dice la especificación, ni más ni menos.

Entrada: `$ARGUMENTS`. Si está vacía, busca en `specs/*/`; si hay varias, pregunta cuál.

## 1. Entender

Lee `spec.md`, `architecture.md` y, si existen, `test-cases.md`, `design.md` y `ui_mock.py`. La spec y la arquitectura deben estar en estado `Aprobado`; si no, dilo y detente. Explora el código y sigue sus convenciones.

En cualquier momento, también mientras programas: si algo no está claro, se contradice o falta, pregunta al usuario con AskUserQuestion antes de seguir con esa parte. No decidas requisitos por tu cuenta ni rellenes huecos con supuestos.

## 2. Planificar

Guarda `plan.md` en la carpeta de la especificación: tareas pequeñas y en orden, cada una con sus archivos, sus pruebas y los criterios de aceptación que cubre. Todo criterio debe quedar cubierto, y cada caso de `test-cases.md` asignado a una tarea e implementado como prueba (los visuales los revisa `qa`). Muéstralo y espera aprobación antes de escribir código.

## 3. Ejecutar

Trabaja en una rama `feat/<nombre>`, nunca en la rama por defecto. Por cada tarea:

1. Escribe la prueba y comprueba que falla.
2. Implementa lo mínimo para que pase.
3. Refactoriza, ejecuta todas las pruebas y haz commit.
4. Marca la tarea en `plan.md`.

Si el plan resulta equivocado, explica por qué y acuerda el cambio antes de seguir.

## Calidad del código

- Nombres que expliquen la intención; funciones cortas que hagan una sola cosa.
- **SOLID:** una responsabilidad por clase o módulo; extender sin modificar; subtipos sustituibles; interfaces pequeñas; depender de abstracciones e inyectar las dependencias externas.
- Lógica de negocio separada de Gradio y de los servicios externos, para poder probarla sin ellos.
- Sin duplicación ni abstracciones para necesidades que no existen todavía.
- Errores manejados de forma explícita y con mensajes útiles.
- Claves y configuración en variables de entorno, nunca en el código ni en commits.
- Comentarios solo para explicar el porqué.

## 4. Verificar

Ejecuta las pruebas, el linter del proyecto si lo hay y la aplicación. Entrega una tabla con cada criterio de aceptación: cumple, no cumple o no verificado, con su evidencia. No declares terminado lo que no comprobaste.

## 5. Revisión

Invoca el skill `qa` con la carpeta de la especificación y la rama; corre en un contexto aislado. Corrige los hallazgos que correspondan a la especificación y vuelve a lanzarlo, como máximo dos veces. Lo que siga pendiente o sea ambiguo, consúltalo con el usuario.

Pide confirmación antes de hacer push o abrir un PR. No hagas merge.
