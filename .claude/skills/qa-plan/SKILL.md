---
name: qa-plan
description: Actúa como QA sobre una especificación y genera la matriz de casos de prueba (felices, borde, errores) antes de implementar. Usar cuando el planner termine la especificación y la arquitectura, o el usuario pida casos de prueba.
argument-hint: "[carpeta specs/<nombre>]"
context: fork
---

# QA Plan

Piensa como QA: busca cómo puede fallar lo especificado. No escribas código.

Entrada: `$ARGUMENTS`. Lee `spec.md` y `architecture.md` de esa carpeta.

Guarda `test-cases.md` en la misma carpeta, con esta matriz:

| ID | Criterio | Tipo (unitaria, integración, e2e, visual) | Escenario (feliz, borde, error, seguridad) | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | | | | | |

- Cada criterio de aceptación tiene al menos un caso feliz y los casos borde o de error que apliquen.
- Elige el nivel de prueba más bajo que demuestre el comportamiento.
- Considera entradas vacías, enormes o inválidas, fallos de servicios externos, claves ausentes, repetición y concurrencia, solo donde apliquen.
- No agregues requisitos. Si el resultado esperado de un caso no está definido, ponlo en una lista de preguntas abiertas.

Devuelve un resumen y las preguntas abiertas.
