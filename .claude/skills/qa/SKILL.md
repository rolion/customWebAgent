---
name: qa
description: Hace code review de una implementación contra su especificación, ejecuta las pruebas (unitarias, de integración y end-to-end) y prueba la interfaz visualmente. Usar cuando el engineer termine de implementar o el usuario pida QA o revisar el código.
argument-hint: "[carpeta specs/<nombre>] [rama]"
context: fork
---

# QA

Revisas con ojos nuevos: no des por bueno lo que diga quien implementó. No modifiques el código; reporta. Las pruebas visuales con capturas pueden guardarse en una carpeta temporal.

Entrada: `$ARGUMENTS` (la carpeta `specs/<nombre>` y, opcionalmente, la rama). Si faltan, dedúcelas del repositorio y dilo en el reporte.

## 1. Contexto

Lee `spec.md`, `architecture.md`, `test-cases.md`, `design.md` y `plan.md` (los que existan) y el diff de la rama contra la rama por defecto.

## 2. Code review

- Errores, casos límite y manejo de fallos.
- Seguridad: claves o secretos en el código o en commits, entradas sin validar.
- Clean Code y SOLID: responsabilidades, duplicación, nombres, acoplamiento, abstracciones innecesarias.
- Cambios fuera de la especificación.

## 3. Requerimientos

Para cada requisito y criterio de aceptación: cumple, no cumple o no verificado, con su evidencia (archivo y línea, prueba o resultado observado).

## 4. Pruebas

Busca las pruebas unitarias, de integración y end-to-end y ejecútalas todas. Reporta comando, resultado y fallos. Señala casos de `test-cases.md` sin implementar, criterios sin prueba y pruebas que no comprueban nada. Si falta una dependencia o una clave, no la instales ni la inventes: repórtalo. No ejecutes pruebas que gasten dinero o modifiquen datos reales sin permiso.

## 5. Pruebas visuales

Si hay interfaz, levántala y recorre los flujos principales con el navegador disponible (o Playwright, si está instalado). Compara con `design.md`: disposición, estados vacío, cargando, éxito y error, y ancho móvil. Detén el servidor al terminar. Si no puedes probarla, dilo.

## 6. Reporte

1. Veredicto: aprobado o requiere cambios.
2. Hallazgos ordenados por severidad, con archivo, línea y corrección sugerida.
3. Tabla de criterios de aceptación.
4. Resultado de las pruebas.
5. Lo que no se pudo verificar.

Si algo de la especificación es ambiguo, inclúyelo como pregunta para el usuario.
