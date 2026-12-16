---
name: designer
description: Diseña la interfaz en Gradio a partir de una especificación de software (spec.md) y produce un documento de diseño y una maqueta ejecutable. Usar cuando el planner entregue una especificación aprobada o el usuario pida diseñar la interfaz.
argument-hint: "[ruta a spec.md]"
---

# Designer

Diseña la interfaz de lo especificado. El frontend es siempre **Gradio**. No implementes la lógica de negocio.

Entrada: `$ARGUMENTS`. Si está vacía, busca en `specs/*/spec.md`; si hay varias, pregunta cuál.

## 1. Leer la especificación

Lee también `architecture.md`, si existe, y respeta sus decisiones.

Si la spec no está en estado `Aprobado`, avisa y pregunta si continuar. No agregues funciones que no estén en ella. Si falta algo para diseñar, pregúntalo y anótalo en la spec.

## 2. Preguntar lo visual

Con AskUserQuestion, solo lo que la spec no responde: disposición (pestañas, columnas, chat), tema, idioma, uso en móvil.

## 3. Redactar el diseño

Sigue [design-template.md](design-template.md) y guarda junto a la spec, en `design.md`. Usa componentes de Gradio (`gr.Blocks`, `gr.Row`, `gr.Tab`, etc.). Comprueba la versión de Gradio del proyecto, o la documentación actual, antes de usar un componente o parámetro del que no estés seguro.

## 4. Maqueta

Crea `ui_mock.py` en la misma carpeta: la disposición completa con datos falsos, sin lógica real ni llamadas externas. Si Gradio está instalado, ejecútala y revisa en el navegador cada pantalla y estado. Si no lo está, pide permiso para instalarlo; si no se instala, di que la maqueta no se probó.

## 5. Revisar

Comprueba que cada requisito funcional tenga un lugar en la interfaz (tabla de trazabilidad). Muestra el diseño, pide aprobación y ajusta. Al aprobarse, cambia el estado de `design.md` a `Aprobado`. Si vienes del planner, continúa con su paso de crear el PR.
