import streamlit as st
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
from decouple import config
from chromadb_inmuebles import InmueblesRAG
from chromadb_usuarios import UsuariosRAG
import mensajes_negociacion as mn

# ── LLM y bases de datos ────────────────────────────────────────
llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=config("GEMINI_API_KEY"),
    temperature=0.3,
)

rag_inmuebles = InmueblesRAG()
rag_usuarios  = UsuariosRAG()


# ══════════════════════════════════════════════════════════════
#  UTILIDADES
# ══════════════════════════════════════════════════════════════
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
        backstory="Experto en entender las necesidades de compradores e inquilinos. Extrae lo más relevante del contexto antes de redactar cualquier comunicación.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    redactor = Agent(
        role="Redactor de mensajes inmobiliarios",
        goal="Redactar un mensaje formal, claro y breve basado en el contexto analizado",
        backstory="Especialista en comunicación escrita del sector inmobiliario. Transforma intenciones informales en mensajes profesionales y directos.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )
    estratega = Agent(
        role="Estratega de comunicación",
        goal="Revisar el mensaje y añadir un matiz estratégico sutil que favorezca al interesado",
        backstory="Psicólogo de la negociación. Añade elementos sutiles al mensaje sin que parezca forzado.",
        llm=llm, verbose=False, allow_delegation=False, max_iter=2,
    )

    info = (f"{inmueble['tipo_inmueble']} en {inmueble['ubicacion']}, "
            f"{inmueble['metros']}m², {inmueble['habitaciones']} hab, "
            f"{inmueble['precio']:,}€ ({inmueble['tipo_operacion']})")

    tarea_contexto = Task(
        description=(f"Inmueble: {info}\nMensaje informal: «{mensaje_informal}»\n\n"
                     "Analiza la intención real y qué aspectos del inmueble son más relevantes. "
                     "Produce un resumen de contexto breve para el redactor."),
        expected_output="Resumen de contexto: intención del usuario y puntos clave del inmueble.",
        agent=contextualizador,
    )
    tarea_redaccion = Task(
        description="Usando el contexto anterior, redacta el mensaje formal. Máximo 3 frases, profesional y directo.",
        expected_output="Mensaje formal redactado.",
        agent=redactor, context=[tarea_contexto],
    )
    tarea_estrategia = Task(
        description="Revisa el mensaje. Añade un matiz estratégico sutil (solvencia, interés genuino). No lo alargues. Devuelve solo el mensaje final.",
        expected_output="Mensaje final con matiz estratégico, listo para enviar.",
        agent=estratega, context=[tarea_redaccion],
    )

    crew = Crew(
        agents=[contextualizador, redactor, estratega],
        tasks=[tarea_contexto, tarea_redaccion, tarea_estrategia],
        process=Process.sequential, verbose=False, memory=False, max_rpm=5,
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

    info = (f"{inmueble['tipo_inmueble']} en {inmueble['ubicacion']}, "
            f"{inmueble['metros']}m², precio {inmueble['precio']:,}€ ({inmueble['tipo_operacion']})")

    tarea_analisis = Task(
        description=(f"Conversación sobre ({info}):\n\n{hilo}\n\n"
                     "Determina: disposición del propietario, puntos acordados y pendientes."),
        expected_output="Análisis del estado de la negociación.",
        agent=analizador,
    )
    tarea_valoracion = Task(
        description=(f"Inmueble: {info}\nObjetivo: «{objetivo}»\n\n"
                     "Evalúa si hay margen de negociación y estima un precio alternativo razonable."),
        expected_output="Evaluación del margen con precio alternativo razonado.",
        agent=valorador, context=[tarea_analisis],
    )
    tarea_oferta = Task(
        description=(f"Con el análisis y la valoración, y el objetivo «{objetivo}», "
                     "redacta una oferta formal lista para enviar. Precio propuesto, condiciones, tono respetuoso. Máximo 4 frases."),
        expected_output="Oferta formal lista para enviar.",
        agent=negociador, context=[tarea_analisis, tarea_valoracion],
    )

    crew = Crew(
        agents=[analizador, valorador, negociador],
        tasks=[tarea_analisis, tarea_valoracion, tarea_oferta],
        process=Process.sequential, verbose=False, memory=False, max_rpm=5,
    )
    return str(crew.kickoff())


# ══════════════════════════════════════════════════════════════
#  FLUJO JERÁRQUICO – Diseño
# ══════════════════════════════════════════════════════════════
CODIGO_JERARQUICO = '''from crewai import Agent, Task, Crew, Process, LLM
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

manager_llm = LLM(model="gemini/gemini-2.5-pro", api_key=GEMINI_API_KEY)

detector = Agent(
    role="Detective de acuerdos",
    goal="Leer la conversación y determinar si las partes han llegado a un acuerdo",
    backstory="Experto en detectar consensos. Identifica si hay trato cerrado y qué queda pendiente.",
    llm=llm, allow_delegation=False,
)
extractor = Agent(
    role="Extractor de condiciones del trato",
    goal="Extraer todas las condiciones acordadas: precio, fecha, duración, extras",
    backstory="Especialista en contratos. Extrae con precisión los términos pactados.",
    llm=llm, allow_delegation=False,
)
redactor_legal = Agent(
    role="Redactor de documentos legales inmobiliarios",
    goal="Elaborar el documento formal del acuerdo con todas las condiciones extraídas",
    backstory="Abogado inmobiliario. Redacta documentos formales claros y completos.",
    llm=llm, allow_delegation=False,
)
generador_pdf = Agent(
    role="Generador de documentos PDF",
    goal="Convertir el documento formal en un archivo PDF descargable con reportlab",
    backstory="Especialista en generación de documentos. Produce PDFs bien estructurados.",
    llm=llm, allow_delegation=False,
)

tarea_deteccion = Task(
    description="¿Hay acuerdo? ¿En qué mensaje? ¿Qué puntos quedan abiertos?",
    expected_output="ACUERDO ALCANZADO o SIN ACUERDO, con justificación.",
    agent=detector,
)
tarea_extraccion = Task(
    description="Extrae: precio final, fecha de entrada, duración, quién paga qué, extras.",
    expected_output="Lista estructurada de condiciones acordadas.",
    agent=extractor, context=[tarea_deteccion],
)
tarea_redaccion = Task(
    description="Redacta el documento formal del acuerdo con datos de ambas partes y condiciones.",
    expected_output="Documento formal del acuerdo.",
    agent=redactor_legal, context=[tarea_extraccion],
)
tarea_pdf = Task(
    description="Convierte el documento en PDF usando reportlab. Guarda como acuerdo_final.pdf.",
    expected_output="Archivo acuerdo_final.pdf generado.",
    agent=generador_pdf, context=[tarea_redaccion],
)

crew = Crew(
    agents=[detector, extractor, redactor_legal, generador_pdf],
    tasks=[tarea_deteccion, tarea_extraccion, tarea_redaccion, tarea_pdf],
    process=Process.hierarchical,
    manager_llm=manager_llm,
    verbose=True,
)
resultado = crew.kickoff(inputs={"conversacion": historial_chat, "inmueble": info_inmueble})
'''


# ══════════════════════════════════════════════════════════════
#  CSS INLINE DEL CHAT
# ══════════════════════════════════════════════════════════════
CHAT_CSS = """
<style>
.chat-box {
    background: #f0f2f5;
    border-radius: 16px;
    padding: 1.2rem;
    height: 420px;
    overflow-y: auto;
    margin-bottom: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
}
.chat-box::-webkit-scrollbar { width: 6px; }
.chat-box::-webkit-scrollbar-thumb { background: #ccc; border-radius: 10px; }
.bubble-yo {
    align-self: flex-end;
    background: #dcf8c6;
    border-radius: 16px 16px 4px 16px;
    padding: 0.6rem 1rem;
    max-width: 70%;
    font-size: 0.95rem;
    color: #111;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
.bubble-otro {
    align-self: flex-start;
    background: #ffffff;
    border-radius: 16px 16px 16px 4px;
    padding: 0.6rem 1rem;
    max-width: 70%;
    font-size: 0.95rem;
    color: #111;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
.bubble-hora { font-size: 0.72rem; color: #888; margin-top: 0.2rem; text-align: right; }
.bubble-nombre { font-size: 0.78rem; font-weight: 700; color: #667eea; margin-bottom: 0.2rem; }
.chat-empty { text-align: center; color: #aaa; margin: auto; font-size: 0.95rem; }
.inmueble-banner {
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white;
    border-radius: 12px;
    padding: 0.8rem 1.2rem;
    font-size: 0.88rem;
    margin-bottom: 1rem;
    line-height: 1.7;
}
</style>
"""


# ══════════════════════════════════════════════════════════════
#  INTERFAZ STREAMLIT
# ══════════════════════════════════════════════════════════════
def load_css(file_name):
    try:
        with open(file_name) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass


def render_chat(historial: list, mi_telefono: str):
    burbujas = ""
    if not historial:
        burbujas = '<div class="chat-empty">💬 Aún no hay mensajes. ¡Empieza la conversación!</div>'
    else:
        for m in historial:
            clase = "bubble-yo" if m["remitente"] == mi_telefono else "bubble-otro"
            burbujas += (
                f'<div class="{clase}">'
                f'<div class="bubble-nombre">{m["remitente"]}</div>'
                f'{m["texto"]}'
                f'<div class="bubble-hora">{m["hora"]}</div>'
                f'</div>'
            )
    st.markdown(CHAT_CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="chat-box">{burbujas}</div>', unsafe_allow_html=True)


def pantalla_conexion():
    st.markdown("""
        <div class="agents-main-header">
            <h1>💬 Mensajería Inmobiliaria</h1>
            <p>Contacta directamente con propietarios de inmuebles de nuestra base de datos.</p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📱 Iniciar conversación")

    col1, col2 = st.columns(2)
    with col1:
        mi_tel = st.text_input("Tu teléfono", placeholder="Ej: 698765432", key="input_mi_tel")
    with col2:
        tel_dest = st.text_input("Teléfono del propietario", placeholder="Ej: 612345678", key="input_tel_dest")

    if st.button("🔗 Conectar", use_container_width=True):
        if not mi_tel.strip() or not tel_dest.strip():
            st.warning("Introduce ambos teléfonos.")
            return

        yo = rag_usuarios.buscar_por_telefono(mi_tel.strip())
        if not yo:
            st.error(f"❌ El teléfono {mi_tel} no está registrado en el sistema.")
            return

        inmueble = obtener_inmueble_de_propietario(tel_dest.strip())
        if not inmueble:
            st.error(f"❌ El teléfono {tel_dest} no tiene ningún inmueble asociado.")
            return

        st.session_state["chat_mi_tel"]   = mi_tel.strip()
        st.session_state["chat_tel_dest"] = tel_dest.strip()
        st.session_state["chat_inmueble"] = inmueble
        st.rerun()


def pantalla_chat():
    load_css("crewai_agentes.css")

    # Siempre usar el teléfono del usuario logueado como referencia propia
    usuario_logueado = st.session_state.get("usuario_actual", {})
    mi_tel   = usuario_logueado.get("telefono", st.session_state.get("chat_mi_tel", ""))
    tel_dest = st.session_state["chat_tel_dest"]
    inmueble = st.session_state["chat_inmueble"]
    # Actualizar chat_mi_tel por si acaso
    st.session_state["chat_mi_tel"] = mi_tel

    # Marcar mensajes como leídos al abrir el chat
    mn.marcar_como_leidos(mi_tel, tel_dest, mi_tel)
    historial = mn.obtener_historial(mi_tel, tel_dest)

    col_back, col_title = st.columns([1, 6])
    with col_back:
        if st.button("← Volver"):
            for k in ["chat_mi_tel", "chat_tel_dest", "chat_inmueble", "msg_formalizado", "oferta_generada"]:
                st.session_state.pop(k, None)
            st.rerun()
    with col_title:
        st.markdown(f"### 💬 Chat con {tel_dest}")

    st.markdown(
        f'<div class="inmueble-banner">'
        f'🏠 <strong>{inmueble["tipo_inmueble"]}</strong> · {inmueble["ubicacion"]} · '
        f'{inmueble["metros"]}m² · {inmueble["habitaciones"]} hab · {inmueble["banios"]} baños · '
        f'{inmueble["precio"]:,}€ ({inmueble["tipo_operacion"]})'
        f'</div>',
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["💬 Chat", "🤝 Proponer Oferta", "✅ Cierre del Trato"])

    # ── Tab 1: Chat ────────────────────────────────────────────
    with tab1:
        render_chat(historial, mi_tel)

        col_input, col_enviar, col_formal = st.columns([5, 1, 1.5])
        with col_input:
            texto = st.text_input("Mensaje", placeholder="Escribe tu mensaje...",
                                  key="msg_input", label_visibility="collapsed")
        with col_enviar:
            if st.button("📤", key="btn_enviar", use_container_width=True):
                if texto.strip():
                    mn.guardar_mensaje(mi_tel, tel_dest, mi_tel, texto.strip())
                    st.rerun()
        with col_formal:
            if st.button("✨ Formalizar", key="btn_formal", use_container_width=True):
                if texto.strip():
                    st.session_state["agentes_trabajando"] = True
                    with st.spinner("✨ Formalizando con 3 agentes..."):
                        try:
                            st.session_state["msg_formalizado"] = flujo_formalizar(texto, inmueble)
                        except Exception as e:
                            st.error(f"Error: {e}")
                        finally:
                            st.session_state["agentes_trabajando"] = False
                else:
                    st.warning("Escribe algo primero.")

        if "msg_formalizado" in st.session_state:
            st.markdown("**✨ Mensaje formalizado — puedes copiarlo y enviarlo:**")
            st.info(st.session_state["msg_formalizado"])
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("📤 Enviar este mensaje", use_container_width=True):
                    mn.guardar_mensaje(mi_tel, tel_dest, mi_tel, st.session_state["msg_formalizado"])
                    del st.session_state["msg_formalizado"]
                    st.rerun()
            with col_b:
                if st.button("❌ Descartar", use_container_width=True):
                    del st.session_state["msg_formalizado"]
                    st.rerun()

    # ── Tab 2: Proponer Oferta ──────────────────────────────────
    with tab2:
        st.markdown("""
            <div class="agent-header">
                <h2>Proposición de Oferta</h2>
                <p><strong></strong> Analiza · <strong></strong> Valora el precio · <strong></strong> Redacta la oferta</p>
            </div>
        """, unsafe_allow_html=True)

        if not historial:
            st.warning("Primero envía algún mensaje en el chat.")
        else:
            objetivo = st.text_input(
                "🎯 ¿Qué quieres conseguir?",
                placeholder="Ej: Bajar el precio 100€ e incluir comunidad",
                key="objetivo_oferta",
            )
            if st.button("🚀 Generar oferta formal", use_container_width=True, key="btn_oferta"):
                if not objetivo.strip():
                    st.warning("Indica tu objetivo.")
                else:
                    st.session_state["agentes_trabajando"] = True
                    with st.spinner("🤖 Los 3 agentes están preparando tu oferta..."):
                        try:
                            st.session_state["oferta_generada"] = flujo_proponer_oferta(historial, inmueble, objetivo)
                        except Exception as e:
                            st.error(f"Error: {e}")
                        finally:
                            st.session_state["agentes_trabajando"] = False

            if "oferta_generada" in st.session_state:
                st.markdown("#### 📋 Oferta generada")
                st.markdown(f'<div class="resultado-agentes">{st.session_state["oferta_generada"]}</div>',
                            unsafe_allow_html=True)
                if st.button("📤 Enviar esta oferta al chat", use_container_width=True):
                    mn.guardar_mensaje(mi_tel, tel_dest, mi_tel, st.session_state["oferta_generada"])
                    del st.session_state["oferta_generada"]
                    st.rerun()

    # ── Tab 3: Cierre Jerárquico (Diseño) ──────────────────────
    with tab3:
        st.markdown("""
            <div class="agent-header">
                <h2>Revisión y Documento PDF del Trato</h2>
                <p><strong>Manager Agent</strong> coordina la revisión completa y la generación del PDF final.</p>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("""
            <style>
            .hier-card { height: 180px !important; display: flex; flex-direction: column; justify-content: flex-start; }
            </style>
        """, unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns(4)
        cards = [
            ("👑", "Manager Agent",
             "Orquesta el proceso: decide el orden, revisa resultados y garantiza que el PDF final es correcto."),
            ("🔍", "Detective de Acuerdos",
             "Lee la conversación y determina si hay trato cerrado, en qué mensaje y qué quedó abierto."),
            ("📋", "Extractor de Condiciones",
             "Extrae precio final, fecha de entrada, duración, quién paga qué y extras acordados."),
            ("📄", "Redactor Legal + PDF",
             "Elabora el documento formal y lo convierte en un .pdf descargable con reportlab."),
        ]
        for col, (icon, title, desc) in zip([col1, col2, col3, col4], cards):
            with col:
                st.markdown(f"""
                    <div class="agent-card hier-card">
                        <div class="agent-title">{icon} {title}</div>
                        <div class="agent-desc">{desc}</div>
                    </div>
                """, unsafe_allow_html=True)

        st.markdown("### 💻 Código del flujo jerárquico")
        st.code(CODIGO_JERARQUICO, language="python")


# ══════════════════════════════════════════════════════════════
#  PUNTO DE ENTRADA
# ══════════════════════════════════════════════════════════════
def agentes():
    load_css("crewai_agentes.css")

    # Si venimos del buzón con una conversación ya seleccionada
    if "buzon_abrir_chat" in st.session_state:
        datos = st.session_state.pop("buzon_abrir_chat")
        st.session_state["chat_mi_tel"]   = datos["mi_tel"]
        st.session_state["chat_tel_dest"] = datos["otro_tel"]
        st.session_state["chat_inmueble"] = datos["inmueble"]

    if "chat_mi_tel" not in st.session_state:
        pantalla_conexion()
    else:
        pantalla_chat()