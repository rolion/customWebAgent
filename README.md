# Custom Web Agents

Skills de Claude Code para pasar de un requerimiento a una implementación.

```
requerimiento -> /planner -> specs/<nombre>/{spec,architecture}.md -> /designer -> design.md + ui_mock.py -> /create-pr -> PR en GitHub -> /engineer -> plan.md + código
```

- `/planner <link de Trello | documento | descripción>`: analiza, pregunta, escribe la especificación y analiza la arquitectura.
- `/designer <ruta a spec.md>`: diseña la interfaz en Gradio. El planner lo invoca al aprobarse la especificación.
- `/create-pr <specs/nombre>`: crea el PR con los documentos aprobados. El planner lo invoca al final.
- `/engineer <specs/nombre>`: planifica e implementa la especificación aprobada, con pruebas, Clean Code y SOLID.

Los links de Trello requieren el conector de Trello.
