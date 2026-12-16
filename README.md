# Custom Web Agents

Skills de Claude Code para pasar de un requerimiento a un diseño de interfaz.

```
requerimiento -> /planner -> specs/<nombre>/{spec,architecture}.md -> /designer -> design.md + ui_mock.py
```

- `/planner <link de Trello | documento | descripción>`: analiza, pregunta, escribe la especificación y analiza la arquitectura.
- `/designer <ruta a spec.md>`: diseña la interfaz en Gradio. El planner lo invoca al aprobarse la especificación.

Los links de Trello requieren el conector de Trello.
