# /backend/crewai_agentes.py
from crewai import Agent, Task, Crew, Process, LLM
from decouple import config
from chromadb_inmuebles import InmueblesRAG
from chromadb_usuarios import UsuariosRAG

# ── LLM y bases de datos ────────────────────────────────────────
llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=config("GEMINI_API_KEY"),
    temperature=0.3,
)

rag_inmuebles = InmueblesRAG()
rag_usuarios  = UsuariosRAG()

def obtener_inmueble_de_propietario(telefono: str):
    todos = rag_inmuebles.obtener_todos()
    for r in todos:
        if telefono.strip() in str(r["metadata"].get("contacto", "")):
            return r["metadata"]
    return None

# ══════════════════════════════════════════════════════════════
#  FLUJO SECUENCIAL 1 – Formalizar mensaje (3 agentes)
# ══════════════════════════════════════════════════════════════
def flujo_formalizar(mensaje_informal: str, inmueble: dict) -> str:
    contextualizador = Agent(
        role="Contextualizador inmobiliario",
        goal="Analizar el inmueble y la intención del usuario para sentar las bases del mensaje",
        backstory="Experto en entender las necesidades de compradores e inquilinos. Extrae lo más relevante.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    redactor = Agent(
        role="Redactor de mensajes inmobiliarios",
        goal="Redactar un mensaje formal, claro y breve basado en el contexto analizado",
        backstory="Especialista en comunicación escrita del sector inmobiliario. Profesional y directo.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    estratega = Agent(
        role="Estratega de comunicación",
        goal="Revisar el mensaje y añadir un matiz estratégico sutil que favorezca al interesado",
        backstory="Psicólogo de la negociación. Añade elementos sutiles al mensaje sin que parezca forzado.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )

    info = f"{inmueble['tipo_inmueble']} en {inmueble['ubicacion']}, {inmueble['metros']}m², {inmueble['habitaciones']} hab, {inmueble['precio']}€ ({inmueble['tipo_operacion']})"

    tarea_contexto = Task(
        description=f"Inmueble: {info}\nMensaje informal: «{mensaje_informal}»\nAnaliza la intención real y qué aspectos son relevantes. Resumen breve para el redactor.",
        expected_output="Resumen de contexto: intención del usuario y puntos clave del inmueble.",
        agent=contextualizador,
    )
    tarea_redaccion = Task(
        description="Usando el contexto anterior, redacta el mensaje formal. Máximo 3 frases, profesional y directo.",
        expected_output="Mensaje formal redactado.",
        agent=redactor, context=[tarea_contexto],
    )
    tarea_estrategia = Task(
        description="Revisa el mensaje. Añade un matiz estratégico sutil (solvencia, interés). No lo alargues. Devuelve solo el mensaje final.",
        expected_output="Mensaje final con matiz estratégico, listo para enviar.",
        agent=estratega, context=[tarea_redaccion],
    )

    crew = Crew(
        agents=[contextualizador, redactor, estratega],
        tasks=[tarea_contexto, tarea_redaccion, tarea_estrategia],
        process=Process.sequential, verbose=False, memory=False
    )
    return str(crew.kickoff())

# ══════════════════════════════════════════════════════════════
#  FLUJO SECUENCIAL 2 – Proponer oferta formal (3 agentes)
# ══════════════════════════════════════════════════════════════
def flujo_proponer_oferta(historial: list, inmueble: dict, objetivo: str) -> str:
    hilo = "\n".join([f"{m['remitente']} ({m['hora']}): {m['texto']}" for m in historial])

    analizador = Agent(
        role="Analizador de conversaciones inmobiliarias",
        goal="Determinar el estado actual de la negociación leyendo el historial del chat",
        backstory="Especialista en leer entre líneas. Detecta el tono y disposición del propietario.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    valorador = Agent(
        role="Valorador inmobiliario",
        goal="Evaluar si el precio del inmueble tiene margen real de negociación",
        backstory="Tasador con amplia experiencia en el mercado español. Analiza el precio y estima el margen razonable.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    negociador = Agent(
        role="Negociador inmobiliario",
        goal="Redactar una oferta formal y estratégica respaldada por el análisis y la valoración",
        backstory="Negociador experto. Formula ofertas concretas y bien argumentadas.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )

    info = f"{inmueble['tipo_inmueble']} en {inmueble['ubicacion']}, {inmueble['metros']}m², precio {inmueble['precio']}€ ({inmueble['tipo_operacion']})"

    tarea_analisis = Task(
        description=f"Conversación sobre ({info}):\n\n{hilo}\n\nDetermina: disposición del propietario, puntos acordados y pendientes.",
        expected_output="Análisis del estado de la negociación.",
        agent=analizador,
    )
    tarea_valoracion = Task(
        description=f"Inmueble: {info}\nObjetivo: «{objetivo}»\n\nEvalúa si hay margen de negociación y estima un precio alternativo razonable.",
        expected_output="Evaluación del margen con precio alternativo razonado.",
        agent=valorador, context=[tarea_analisis],
    )
    tarea_oferta = Task(
        description=f"Con el análisis y la valoración, y el objetivo «{objetivo}», redacta una oferta formal lista para enviar. Precio propuesto, condiciones, tono respetuoso. Máximo 4 frases.",
        expected_output="Oferta formal lista para enviar.",
        agent=negociador, context=[tarea_analisis, tarea_valoracion],
    )

    crew = Crew(
        agents=[analizador, valorador, negociador],
        tasks=[tarea_analisis, tarea_valoracion, tarea_oferta],
        process=Process.sequential, verbose=False, memory=False
    )
    return str(crew.kickoff())

CODIGO_JERARQUICO = '''from crewai import Agent, Task, Crew, Process, LLM
# ... Código simulado del diseño jerárquico que tenías en Streamlit
'''