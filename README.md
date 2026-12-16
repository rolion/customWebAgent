# Custom Web Agents

Skills de Claude Code para pasar de un requerimiento a una implementación.

```
requerimiento -> /planner -> specs/<nombre>/{spec,architecture,test-cases}.md -> /designer -> design.md + ui_mock.py -> /create-pr -> PR en GitHub -> /engineer -> plan.md + código -> /qa
```

- `/planner <link de Trello | documento | descripción>`: analiza, pregunta, escribe la especificación y analiza la arquitectura.
- `/designer <ruta a spec.md>`: diseña la interfaz en Gradio. El planner lo invoca al aprobarse la especificación.
- `/create-pr <specs/nombre>`: crea el PR con los documentos aprobados. El planner lo invoca al final.
- `/engineer <specs/nombre>`: planifica e implementa la especificación aprobada, con pruebas, Clean Code y SOLID. El planner lo invoca directamente después de la aprobación y el PR.
- `/qa <specs/nombre>`: code review, verificación de requerimientos, pruebas y revisión visual, en un contexto aislado. El engineer lo invoca al terminar.
- `/qa-plan <specs/nombre>`: matriz de casos de prueba, en un contexto aislado. El planner lo invoca antes de la aprobación.

Los links de Trello requieren el conector de Trello.
