import os

# Las pruebas no deben salir a la red; Gradio lo hace si la telemetría está activa.
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
