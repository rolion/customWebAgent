---
name: create-pr
description: Crea en GitHub el pull request de una especificación aprobada, con título significativo y descripción. Usar cuando el planner termine con todo aprobado o el usuario pida el PR de una especificación.
argument-hint: "[carpeta specs/<nombre>]"
---

# Create PR

Publica en un PR los documentos de una especificación aprobada.

Entrada: `$ARGUMENTS`. Si está vacía, busca en `specs/*/`; si hay varias, pregunta cuál.

## 1. Comprobar

- `spec.md` y `architecture.md` deben estar en estado `Aprobado`, igual que `design.md` si existe. `test-cases.md` se incluye en el PR. Si alguno no lo está, dilo y detente.
- Debe haber remoto `origin` y `gh auth status` correcto.
- Si ya hay un PR abierto para la rama `spec/<nombre>`, actualízalo (`gh pr edit` y push) en vez de crear otro.

## 2. Preparar título y descripción

- **Título:** dice qué se va a construir, en menos de 70 caracteres. Ejemplo: `Especificación: configurar entorno y API key`. No uses nombres genéricos como "cambios" o "nueva spec".
- **Descripción**, tomada de los documentos, sin inventar nada:

```markdown
## Resumen
## Resultado esperado
## Criterios de aceptación
- [ ] CA-01: ...
## Arquitectura
## Documentos incluidos
## Preguntas abiertas
## Origen
```

Aclara en el resumen que el PR contiene la especificación y el diseño, no la implementación.

Muestra título, descripción y lista de archivos, y pide confirmación antes del push. Revisa que no haya claves ni secretos.

## 3. Crear el PR

Trabaja en un worktree temporal para no cambiar de rama ni arrastrar commits ajenos:

1. `git fetch origin` y averigua la rama por defecto.
2. Crea la rama `spec/<nombre>` desde `origin/<rama por defecto>` en un worktree temporal fuera del proyecto. Si la rama ya existe, úsala.
3. Copia solo `specs/<nombre>/`, haz commit y `git push -u origin spec/<nombre>`.
4. `gh pr create --base <rama por defecto> --head spec/<nombre>` con la descripción en un archivo (`--body-file`).
5. Elimina el worktree temporal y entrega el link del PR.

No hagas merge ni force push.
