# Custom Web Agents

Skills de Claude Code para pasar de un requerimiento a un diseño de interfaz.

```
requerimiento -> /planner -> specs/<nombre>/{spec,architecture}.md -> /designer -> design.md + ui_mock.py -> /create-pr -> PR en GitHub
```

- `/planner <link de Trello | documento | descripción>`: analiza, pregunta, escribe la especificación y analiza la arquitectura.
- `/designer <ruta a spec.md>`: diseña la interfaz en Gradio. El planner lo invoca al aprobarse la especificación.
- `/create-pr <specs/nombre>`: crea el PR con los documentos aprobados. El planner lo invoca al final.

Los links de Trello requieren el conector de Trello.
