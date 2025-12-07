Ejercicio Grupal 4 – Módulo 3
Aprobación de Acciones Sensibles con LangChain & LangGraph

Este repositorio contiene la implementación de un agente con Human-in-the-Loop (HITL) para controlar acciones sensibles, como la creación de archivos, desarrollado en el contexto del Diplomado en IA Generativa.

El agente utiliza middleware HITL para:

Detectar acciones sensibles (escribir_archivo)

Mostrar una previa de la acción al usuario

Solicitar una decisión (approve, edit, reject)

Reanudar la ejecución según la instrucción humana

Tecnologías

Python 3.11+

LangChain

LangGraph

HumanInTheLoopMiddleware

Entorno virtual (.venv)

GitHub Desktop

Ejecución
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt  # opcional si se incluye
python ejercicio_grupal_4.py


Importante: El archivo .env (API Keys) no se incluye y está protegido mediante .gitignore.
