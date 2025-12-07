import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env (OPENAI_API_KEY)
load_dotenv()

# ==== IMPORTS DE LANGCHAIN / LANGGRAPH ====
from langchain.tools import tool
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from rich.pretty import pprint


# ==== 1. TOOL SENSIBLE: escribir_archivo ====
@tool
def escribir_archivo(nombre: str, contenido: str) -> str:
    """Escribe un archivo de texto en disco. ACCIÓN SENSIBLE."""
    with open(nombre, "w", encoding="utf-8") as f:
        f.write(contenido)
    return f"✓ Archivo '{nombre}' creado exitosamente."


# ==== 2. PROMPT DEL SISTEMA DEL AGENTE ====
SYS_PROMPT = (
    "Ayuda al usuario creando archivos cuando lo solicite. "
    "Si ya has creado un archivo con escribir_archivo como respuesta "
    "a una misma solicitud, no vuelvas a llamar a escribir_archivo. "
    "En su lugar, informa al usuario que el archivo ya fue creado."
)


# ==== 3. FUNCIÓN PARA CREAR EL AGENTE CON HITL ====
def build_agent():
    """
    Crea el agente con:
    - Modelo de chat de OpenAI
    - Tool sensible escribir_archivo
    - Middleware Human-in-the-Loop para aprobar/editar/rechazar
    - Checkpointer en memoria para poder reanudar
    """
    model = init_chat_model("openai:gpt-5-mini", temperature=1)

    agent = create_agent(
        model=model,
        tools=[escribir_archivo],
        system_prompt=SYS_PROMPT,
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    # Definimos que escribir_archivo es acción sensible
                    "escribir_archivo": {
                        "allowed_decisions": ["approve", "edit", "reject"]
                    }
                }
            )
        ],
        checkpointer=InMemorySaver(),
    )
    return agent


# ==== 4. LÓGICA PRINCIPAL: flujo de aprobación ====
def ejecutar_flujo():
    """
    1. Pide instrucción al usuario.
    2. Invoca el agente.
    3. Si hay acción sensible, muestra la PREVIA y pregunta approve/edit/reject.
    4. Reanuda el agente con Command(resume=...).
    """

    # Config del grafo (thread_id para este hilo de conversación)
    config = {"configurable": {"thread_id": "ejercicio-grupo4"}}

    print("=== Ejercicio Grupal 4: Aprobación antes de acciones sensibles ===\n")
    print("Ejemplo: 'Crea un archivo llamado informe.txt con el contenido de un resumen.'\n")

    # Paso 1: pedir instrucción al usuario (en la terminal)
    instruccion = input("Escribe lo que quieres que haga el agente: ").strip()

    # Crear el agente
    agent = build_agent()

    print("\n[1] Enviando solicitud al agente...\n")

    # Paso 2: invocar el agente por primera vez
    resultado = agent.invoke(
        {"messages": [{"role": "user", "content": instruccion}]},
        config=config,
    )

    # Paso 3: revisar si hay interrupción (acción sensible)
    if "__interrupt__" in resultado:
        print("⚠️  ACCIÓN SENSIBLE DETECTADA\n")

        interrupts = resultado["__interrupt__"]
        # Normalmente tendrás una sola interrupción
        interrupt = interrupts[0]
        action_requests = interrupt.value["action_requests"]

        print("=== PREVIA DE LA ACCIÓN SENSIBLE ===")
        print("El agente quiere ejecutar la herramienta 'escribir_archivo' con estos argumentos:\n")
        pprint(action_requests)
        print("\n(Esto simula la 'UI' que muestra la previa antes de escribir el archivo)\n")

        # Paso 4: pedir decisión humana
        decision = input(
            "¿Apruebas la acción? Escribe 'approve', 'edit' o 'reject': "
        ).strip().lower()

        # Construimos el objeto resume para Command
        if decision == "approve":
            print("\n✅ Decisión: APPROVE - Se ejecutará la acción tal cual.\n")
            resume_payload = {
                "decisions": [
                    {
                        "type": "approve",
                    }
                ]
            }

        elif decision == "edit":
            print("\n📝 Decisión: EDIT - Vamos a modificar el contenido antes de crear el archivo.\n")
            # Tomamos los argumentos originales sugeridos por el agente
            original_args = action_requests[0]["args"]
            nombre_original = original_args.get("nombre", "archivo.txt")
            print(f"Nombre de archivo propuesto por el agente: {nombre_original}")

            nuevo_contenido = input(
                "\nEscribe el NUEVO contenido que quieres guardar en el archivo: "
            )

            resume_payload = {
                "decisions": [
                    {
                        "type": "edit",
                        "edited_action": {
                            "name": "escribir_archivo",
                            "args": {
                                "nombre": nombre_original,
                                "contenido": nuevo_contenido,
                            },
                        },
                    }
                ]
            }

        else:
            # Cualquier cosa distinta de approve/edit será reject
            print("\n❌ Decisión: REJECT - No se ejecutará la acción.\n")
            motivo = input("Explica brevemente el motivo del rechazo: ")

            resume_payload = {
                "decisions": [
                    {
                        "type": "reject",
                        "message": motivo,
                    }
                ]
            }

        # Paso 5: reanudar el agente con la decisión tomada
        resultado_final = agent.invoke(
            Command(resume=resume_payload),
            config=config,
        )

        print("\n=== RESPUESTA FINAL DEL AGENTE ===\n")
        mensaje_final = resultado_final["messages"][-1].content
        print(mensaje_final)
        print("\n(Estado completo devuelto por el agente):")
        pprint(resultado_final)

    else:
        # No hubo acciones sensibles, se responde normal
        print("\nNo se detectaron acciones sensibles.")
        print("=== RESPUESTA DEL AGENTE ===\n")
        print(resultado["messages"][-1].content)


# ==== PUNTO DE ENTRADA DEL SCRIPT ====
if __name__ == "__main__":
    # Validación simple de que la API Key está presente
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ ERROR: No se encontró la variable OPENAI_API_KEY.")
        print("   Asegúrate de tener un archivo .env con OPENAI_API_KEY=tu_clave")
    else:
        ejecutar_flujo()
