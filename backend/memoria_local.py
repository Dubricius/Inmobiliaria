import streamlit as st
from langchain_ollama import OllamaLLM
from langchain_core.messages import HumanMessage, AIMessage
import google.generativeai as genai
from decouple import config
import json
import os
from datetime import datetime
import html
from chromadb_inmuebles import InmueblesRAG
import openai_fc as fc

# ✅ NUEVA: Configuración del cliente de Google Gemini
# Asegúrate de cambiar "KEY" en tu archivo .env por tu API Key de Google AI Studio
# o cambiar el nombre aquí a algo como "GEMINI_API_KEY"
genai.configure(api_key=config("GEMINI_API_KEY"))

# Carpeta para guardar historiales
HISTORIALES_DIR = "historiales_usuarios"

def get_chats_file():
    """Retorna el archivo de chats del usuario actual"""
    if not os.path.exists(HISTORIALES_DIR):
        os.makedirs(HISTORIALES_DIR)
    
    usuario = st.session_state.get('usuario_actual', None)
    if usuario:
        return os.path.join(HISTORIALES_DIR, f"historial_chats_{usuario['telefono']}.json")
    return os.path.join(HISTORIALES_DIR, "historial_chats_default.json")

# Inicializar RAG
rag = InmueblesRAG()

def mensaje_a_dict(msg):
    if isinstance(msg, HumanMessage):
        return {'role': 'human', 'content': msg.content}
    elif isinstance(msg, AIMessage):
        return {'role': 'ai', 'content': msg.content}
    return msg

def dict_a_mensaje(data):
    if data['role'] == 'human':
        return HumanMessage(content=data['content'])
    elif data['role'] == 'ai':
        return AIMessage(content=data['content'])
    return data

def cargar_chats():
    chats_file = get_chats_file()
    if os.path.exists(chats_file):
        try:
            with open(chats_file, 'r', encoding='utf-8') as f:
                chats_data = json.load(f)
                for chat_id, chat_info in chats_data.items():
                    chat_info['mensajes'] = [dict_a_mensaje(m) for m in chat_info['mensajes']]
                return chats_data
        except Exception as e:
            print(f"Error al cargar chats: {e}")
            return {}
    return {}

def guardar_chats(chats):
    chats_serializables = {}
    for chat_id, chat_info in chats.items():
        chats_serializables[chat_id] = {
            'titulo': chat_info['titulo'],
            'fecha': chat_info['fecha'],
            'mensajes': [mensaje_a_dict(m) for m in chat_info['mensajes']]
        }
    
    chats_file = get_chats_file()
    try:
        with open(chats_file, 'w', encoding='utf-8') as f:
            json.dump(chats_serializables, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error al guardar chats: {e}")

def crear_nuevo_chat():
    chat_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    if 'todos_los_chats' not in st.session_state:
        st.session_state['todos_los_chats'] = cargar_chats()
    
    st.session_state['todos_los_chats'][chat_id] = {
        'titulo': f"Chat {len(st.session_state['todos_los_chats']) + 1}",
        'fecha': datetime.now().strftime("%d/%m/%Y %H:%M"),
        'mensajes': []
    }
    st.session_state['chat_actual'] = chat_id
    st.session_state['historial'] = []
    guardar_chats(st.session_state['todos_los_chats'])

def generar_prompt_con_rag(inmuebles_encontrados, opcion_vivienda, tipo_vivienda, 
                           zona_secundaria, num_habitaciones, num_banios, metros, precio):
    
    if not inmuebles_encontrados:
        return f"""
Eres un asistente inmobiliario experto.
El usuario buscaba:
- Tipo de operación: {opcion_vivienda}
- Tipo de vivienda: {tipo_vivienda}
- Zona seleccionada: {zona_secundaria}
- Número mínimo de habitaciones: {num_habitaciones}
- Número mínimo de baños: {num_banios}
- Rango de metros cuadrados: entre {metros[0]} y {metros[1]} m²
- Rango de precio: entre {precio[0]} y {precio[1]} euros

No se encontraron inmuebles que cumplan con TODOS estos criterios.
Responde amablemente informando que no hay resultados y sugiere ajustar los filtros.
"""
    
    inmuebles_texto = ""
    for i, inmueble in enumerate(inmuebles_encontrados, 1):
        meta = inmueble['metadata']
        inmuebles_texto += f"""
--- Inmueble {i} ---
- Tipo: {meta['tipo_inmueble']}
- Operación: {meta['tipo_operacion']}
- Ubicación: {meta['ubicacion']}
- Metros: {meta['metros']} m²
- Habitaciones: {meta['habitaciones']}
- Baños: {meta['banios']}
- Precio: {meta['precio']:,} €
- Contacto: {meta['contacto']}
"""
    
    prompt = f"""
Eres un asistente inmobiliario experto y amigable.
El usuario buscaba inmuebles con estos criterios:
- Tipo de operación: {opcion_vivienda}
- Tipo de vivienda: {tipo_vivienda}
- Zona: {zona_secundaria}
- Mínimo {num_habitaciones} habitaciones
- Mínimo {num_banios} baños
- Entre {metros[0]} y {metros[1]} m²
- Entre {precio[0]:,} y {precio[1]:,} euros

He encontrado {len(inmuebles_encontrados)} inmueble(s) que cumplen TODOS los criterios:
{inmuebles_texto}

Tu tarea:
1. Presenta estos inmuebles de forma atractiva y organizada
2. Destaca las características principales de cada uno
3. Explica brevemente por qué son buenas opciones
4. IMPORTANTE: Muestra el número de contacto para cada inmueble
5. NUNCA menciones ni muestres el ID interno del inmueble

Sé cálido, profesional y ayuda al usuario a tomar la mejor decisión.
"""
    return prompt

def modelo_local(modelo):
    return OllamaLLM(model=modelo, temperature=0.1)

def modelo_api(modelo):
    return modelo

def generar_respuesta(prompt, modelo_local_activo, llm_local, modelo_remoto):
    if modelo_local_activo:
        return llm_local.invoke(prompt)

    # ✅ CORRECCIÓN: Si estamos usando el agente de OpenAI, generamos la respuesta con él
    if st.session_state.get("usa_openai", False):
        try:
            respuesta = fc.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Eres un asistente inmobiliario experto."},
                    {"role": "user", "content": prompt}
                ]
            )
            return respuesta.choices[0].message.content
        except Exception as e:
            return f"Error API OpenAI: {e}"

    try:
        # Implementación correcta de Gemini
        modelo_gemini = genai.GenerativeModel(modelo_remoto)
        respuesta = modelo_gemini.generate_content(prompt)
        return respuesta.text

    except Exception as e:
        return f"Error API Gemini: {e}"

def clasificar_consulta(user_input: str, historial) -> dict:
    user_lower = user_input.lower()
    busqueda_keywords = ['busco', 'quiero', 'necesito', 'buscar', 'encontrar', 'inmueble', 
                         'piso', 'casa', 'alquilar', 'comprar', 'alquiler', 'venta']
    historial_keywords = ['anterior', 'ese', 'esa', 'el que', 'la que', 'que me', 
                         'mostraste', 'dijiste', 'mencionaste', 'último', 'primero']
    zona_keywords = ['zona', 'barrio', 'ciudad', 'ubicación', 'vivir en', 'cómo es',
                    'buena zona', 'mal barrio', 'seguro', 'transporte', 'servicios']
    
    if any(keyword in user_lower for keyword in busqueda_keywords):
        return {'tipo': 'busqueda_inmueble', 'requiere_rag': True}
    if any(keyword in user_lower for keyword in historial_keywords) and len(historial) > 0:
        return {'tipo': 'referencia_historial', 'requiere_rag': False}
    if any(keyword in user_lower for keyword in zona_keywords):
        return {'tipo': 'pregunta_zona', 'requiere_rag': False}
    return {'tipo': 'pregunta_general', 'requiere_rag': False}

def manejar_envio(bot_name, modelo_local_activo, llm_local, modelo_remoto):
    user_input = st.session_state.get("mensaje", "").strip()
    if not user_input:
        return

    st.session_state["historial"].append(HumanMessage(content=user_input))
    clasificacion = clasificar_consulta(user_input, st.session_state["historial"])
    
    historial_texto = "\n".join(
        ["Humano: " + m.content if isinstance(m, HumanMessage) else f"{bot_name}: " + m.content
         for m in st.session_state["historial"][:-1]]
    )

    if clasificacion['tipo'] == 'busqueda_inmueble':
        inmuebles_relevantes = rag.buscar_semantica(user_input, n_results=3)
        if inmuebles_relevantes:
            contexto_inmuebles = "\n\n📋 INMUEBLES EN NUESTRA BASE DE DATOS:\n"
            for inmueble in inmuebles_relevantes:
                contexto_inmuebles += rag.formatear_resultado(inmueble) + "\n---\n"
            
            prompt = f"""Eres {bot_name}, un asesor inmobiliario experto y amigable.
HISTORIAL DE CONVERSACIÓN:
{historial_texto}
{contexto_inmuebles}
CONSULTA DEL USUARIO: {user_input}
INSTRUCCIONES:
1. Presenta los inmuebles disponibles que mejor se ajusten a la consulta
2. Usa ÚNICAMENTE los datos reales de los inmuebles mostrados arriba
3. NO inventes inmuebles adicionales
4. Incluye el número de contacto de cada inmueble
5. Sé cálido, profesional y útil
Responde a la consulta del usuario:"""
        else:
            prompt = f"""Eres {bot_name}, un asesor inmobiliario experto.
HISTORIAL:
{historial_texto}
El usuario busca: {user_input}
No encontramos inmuebles que coincidan exactamente. Sugiere amablemente:
1. Ajustar los criterios de búsqueda
2. Usar los filtros de la derecha
3. Ofrecer ayuda para refinar la búsqueda"""
    
    elif clasificacion['tipo'] == 'referencia_historial':
        prompt = f"""Eres {bot_name}, un asesor inmobiliario experto.
HISTORIAL COMPLETO DE LA CONVERSACIÓN:
{historial_texto}
PREGUNTA DEL USUARIO: {user_input}
INSTRUCCIONES:
1. Revisa el historial de la conversación
2. Responde basándote en lo que ya se ha hablado
3. Si mencionaste inmuebles antes, usa esa información exacta
4. Sé preciso y amigable
Responde a la pregunta del usuario:"""
    
    elif clasificacion['tipo'] == 'pregunta_zona':
        inmuebles_zona = rag.buscar_semantica(user_input, n_results=2)
        info_zona = ""
        if inmuebles_zona:
            info_zona = f"\n\n💡 Por cierto, tenemos {len(inmuebles_zona)} inmueble(s) disponible(s) en esa zona si te interesa."
        
        prompt = f"""Eres {bot_name}, un asesor inmobiliario experto.
HISTORIAL:
{historial_texto}
PREGUNTA DEL USUARIO: {user_input}
INSTRUCCIONES:
1. Responde sobre la zona/barrio usando tu conocimiento general
2. Habla sobre: seguridad, transporte, servicios, ambiente, ventajas/desventajas
3. Sé informativo pero honesto
4. Si es relevante, menciona que tienes inmuebles disponibles{info_zona}
Responde de forma útil y profesional:"""
    
    else:
        prompt = f"""Eres {bot_name}, un asesor inmobiliario experto pero también amigable.
HISTORIAL:
{historial_texto}
PREGUNTA: {user_input}
INSTRUCCIONES:
1. Si la pregunta NO está relacionada con inmuebles, responde brevemente de forma amigable
2. Si puedes, relaciona sutilmente tu respuesta con el mundo inmobiliario
3. Mantén un tono profesional pero cercano
4. Después de responder, pregunta si necesita ayuda con inmuebles
Responde:"""

    with st.spinner(f"💭 {bot_name} está pensando..."):
        if st.session_state.get("usa_openai", False):
            # Obtener el email del usuario logueado en la sesión
            email_actual = st.session_state.get('usuario_actual', {}).get('email', 'usuario@desconocido.com')
            respuesta = fc.procesar_mensaje_fc(user_input, st.session_state["historial"][:-1], email_actual)
        else:
            respuesta = generar_respuesta(prompt, modelo_local_activo, llm_local, modelo_remoto)

    st.session_state["historial"].append(AIMessage(content=respuesta))
    
    if 'chat_actual' in st.session_state and st.session_state['chat_actual']:
        chat_id = st.session_state['chat_actual']
        st.session_state['todos_los_chats'][chat_id]['mensajes'] = st.session_state['historial']
        guardar_chats(st.session_state['todos_los_chats'])

def asistente():
    def load_css(file_name):
        with open(file_name) as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    
    load_css('memoria_local.css')
    
    if 'todos_los_chats' not in st.session_state:
        st.session_state['todos_los_chats'] = cargar_chats()
    if "historial" not in st.session_state:
        st.session_state["historial"] = []
    if "mensaje" not in st.session_state:
        st.session_state["mensaje"] = ""
    
    col_main, col_right = st.columns([2.5, 1.3])
    
    with col_main:
        st.markdown("### 💭 Conversación")
        chat_html = """
        <style>
        * { font-family: Arial, sans-serif !important; }
        .chat-container-inner {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 24px 0 0 24px;
            padding: 2rem;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            height: 570px;
            overflow-y: auto;
            margin-bottom: 1.5rem;
        }
        .chat-container-inner::-webkit-scrollbar { width: 8px; }
        .chat-container-inner::-webkit-scrollbar-track { background: rgba(255, 255, 255, 0.1); border-radius: 10px; }
        .chat-container-inner::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.3); border-radius: 10px; }
        .chat-container-inner::-webkit-scrollbar-thumb:hover { background: rgba(255, 255, 255, 0.5); }
        .chat-message {
            padding: 1.8rem;
            border-radius: 20px;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.12);
            animation: messageSlideIn 0.4s ease-out;
            backdrop-filter: blur(10px);
        }
        @keyframes messageSlideIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .user-message {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            margin-left: 15%;
            border-bottom-right-radius: 6px;
        }
        .bot-message {
            background: rgba(255, 255, 255, 0.98);
            color: #2d3748;
            margin-right: 15%;
            border: 1px solid rgba(102, 126, 234, 0.1);
            border-bottom-left-radius: 6px;
        }
        .bot-message b { color: #667eea; }
        </style>
        <div class="chat-container-inner">
        """
        
        if st.session_state["historial"]:
            bot_name = st.session_state.get("bot_name", "Capitán inmobiliario")
            for msg in st.session_state["historial"]:
                content = html.escape(msg.content).replace('\n', '<br>')
                if isinstance(msg, HumanMessage):
                    chat_html += f"""
                        <div class="chat-message user-message">
                            <b style='font-size: 1.1rem;'>👤 Tú</b><br>
                            <span style='font-size: 1rem; line-height: 1.6; margin-top: 0.5rem; display: block;'>{content}</span>
                        </div>
                    """
                else:
                    chat_html += f"""
                        <div class="chat-message bot-message">
                            <b style='font-size: 1.1rem;'>🤖 {bot_name}</b><br>
                            <span style='font-size: 1rem; line-height: 1.8; margin-top: 0.5rem; display: block; white-space: pre-wrap;'>{content}</span>
                        </div>
                    """
        
        chat_html += """
        </div>
        <script>
        var chatContainer = document.querySelector('.chat-container-inner');
        if (chatContainer) {
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }
        </script>
        """
        st.components.v1.html(chat_html, height=650, scrolling=False)
        
        st.markdown(f"""
            <div style='text-align: center; padding: 2rem; background: rgba(255,255,255,0.95); border-radius: 20px; margin-bottom: 1rem; font-family: Arial, sans-serif;'>
                <h2 style='color: #667eea; margin-bottom: 1rem;'>👋 ¡Bienvenido!</h2>
                <p style='color: #666; font-size: 1.1rem;'>Soy tu asistente inmobiliario personal con base de datos RAG.</p>
                <p style='color: #888;'>Usa los filtros o escribe un mensaje para comenzar.</p>
            </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns([5, 1])
        with col1:
            user_input = st.text_input("✏️ Mensaje", key="mensaje", label_visibility="collapsed", placeholder="Escribe aquí tu pregunta...")
        with col2:
            send_button = st.button("📤")
        
        if send_button and user_input:
            if 'chat_actual' not in st.session_state or not st.session_state['chat_actual']:
                crear_nuevo_chat()
            bot_name = st.session_state.get("bot_name", "Capitán inmobiliario")
            modelo_local_activo = st.session_state.get("modelo_local_activo", True)
            llm_local = st.session_state.get("llm_local", None)
            modelo_remoto = st.session_state.get("modelo_remoto", None)
            manejar_envio(bot_name, modelo_local_activo, llm_local, modelo_remoto)
            st.rerun()
    
    with col_right:
        st.markdown("### 🔍 Filtros de Búsqueda")
        datos_ubicacion = {
            "Madrid": sorted(["Madrid - Centro", "Madrid - Arganzuela", "Madrid - Salamanca", "Madrid - Chamartin", "Madrid - Tetuán", "Melilla - Paseo"]),
            "Valencia": sorted(["Valencia - Ruzafa", "Valencia - Playa", "Valencia - Benimaclet", "Valencia - Ciutat Vella", "Valencia - Campanar"]),
            "Sevilla": sorted(["Sevilla - Triana", "Sevilla - Nervión", "Sevilla - Macarena", "Sevilla - Los Remedios", "Sevilla - Centro"]),
            "Barcelona": sorted(["Barcelona - Gracia", "Barcelona - Eixample", "Barcelona - Sants", "Barcelona - Les Corts", "Barcelona - Sant Marti", "Barcelona - Sant Martí"]),
            "Bilbao": sorted(["Bilbao - Abando", "Bilbao - Indautxu", "Bilbao - Casco Viejo", "Bilbao - Deusto", "Bilbao - San Francisco"])
        }

        opcion_vivienda = st.selectbox("🏢 Operación", ["Alquiler", "Compra"], key="opcion_vivienda")
        tipo_vivienda = st.selectbox("🏘️ Tipo", ["Piso", "Casa"], key="tipo_vivienda")
        ciudad = st.selectbox("🌆 Ciudad", list(datos_ubicacion.keys()), key="ciudad")
        zona = st.selectbox("📍 Zona", datos_ubicacion[ciudad], key="zona")

        col1, col2 = st.columns(2)
        with col1:
            num_habitaciones = st.selectbox("🛏️ Hab.", [1, 2, 3, 4, 5], index=1, key="habitaciones")
        with col2:
            num_banios = st.selectbox("🚿 Baños", [1, 2, 3], key="banos")

        st.markdown("📏 **Metros m²**")
        metros = st.slider("Metros", 40, 250, (40, 120), key="metros", label_visibility="collapsed")

        st.markdown("💰 **Precio €**")
        if opcion_vivienda == "Alquiler":
            precio = st.slider("Precio", 500, 2000, (500, 1250), key="precio", label_visibility="collapsed")
        else:
            precio = st.slider("Precio", 40000, 700000, (40000, 350000), key="precio", label_visibility="collapsed")

        st.markdown("<div style='margin-top: 5rem;'>", unsafe_allow_html=True)

        if st.button("🔎 Buscar Inmuebles", use_container_width=True):
            if 'chat_actual' not in st.session_state or not st.session_state['chat_actual']:
                crear_nuevo_chat()
            
            bot_name = st.session_state.get("bot_name", "Capitán inmobiliario")
            modelo_local_activo = st.session_state.get("modelo_local_activo", True)
            llm_local = st.session_state.get("llm_local", None)
            modelo_remoto = st.session_state.get("modelo_remoto", None)
            
            with st.spinner(f"🔍 {bot_name} está buscando en la base de datos..."):
                inmuebles_encontrados = rag.buscar_con_filtros(
                    tipo_operacion=opcion_vivienda,
                    tipo_vivienda=tipo_vivienda,
                    zona=zona,
                    habitaciones=num_habitaciones,
                    banios=num_banios,
                    metros_min=metros[0],
                    metros_max=metros[1],
                    precio_min=precio[0],
                    precio_max=precio[1]
                )
                prompt_filtrado = generar_prompt_con_rag(
                    inmuebles_encontrados, opcion_vivienda, tipo_vivienda, zona,
                    num_habitaciones, num_banios, metros, precio
                )
                respuesta = generar_respuesta(
                    prompt_filtrado, modelo_local_activo, llm_local, modelo_remoto
                )

            st.session_state["historial"].append(AIMessage(content=respuesta))
            
            if st.session_state['chat_actual']:
                chat_id = st.session_state['chat_actual']
                st.session_state['todos_los_chats'][chat_id]['mensajes'] = st.session_state['historial']
                guardar_chats(st.session_state['todos_los_chats'])
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)
    
    with st.sidebar:
        st.markdown("### ⚙️ Configuración")
        
        opcion = st.selectbox(
            "🤖 Modelo IA", 
            ["Modelo por defecto", "Modelo rápido", "Modelo extenso", "✨ Asistente Experto (OpenAI FC)"], 
            key="modelo_selector"
        )
        modelo_local_activo = (opcion == "Modelo por defecto")
        usa_openai = (opcion == "✨ Asistente Experto (OpenAI FC)")

        if modelo_local_activo:
            llm_local = modelo_local("llama3.2:1b")
            modelo_remoto = None
        elif usa_openai:
            llm_local = None
            modelo_remoto = None # Lo manejamos aparte
        elif opcion == "Modelo rápido":
            llm_local = None
            modelo_remoto = modelo_api("gemini-2.5-flash")
        else:
            llm_local = None
            modelo_remoto = modelo_api("gemma-3-27b-it")
            
        st.session_state["modelo_local_activo"] = modelo_local_activo
        st.session_state["usa_openai"] = usa_openai
        st.session_state["llm_local"] = llm_local
        st.session_state["modelo_remoto"] = modelo_remoto
        
        st.markdown("### 💬 Historial de Chats")
        
        if st.button("➕ Nuevo Chat", use_container_width=True, key="nuevo_chat_btn"):
            crear_nuevo_chat()
            st.rerun()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.session_state['todos_los_chats']:
            for chat_id, chat_data in sorted(st.session_state['todos_los_chats'].items(), reverse=True):
                col1, col2 = st.columns([1.5, 1])
                with col1:
                    if st.button(f"{chat_data['titulo']}", key=f"chat_{chat_id}", use_container_width=True):
                        st.session_state['chat_actual'] = chat_id
                        st.session_state['historial'] = chat_data['mensajes']
                        st.rerun()
                with col2:
                    if st.button("🗑️", key=f"del_{chat_id}"):
                        del st.session_state['todos_los_chats'][chat_id]
                        guardar_chats(st.session_state['todos_los_chats'])
                        if st.session_state.get('chat_actual') == chat_id:
                            st.session_state['chat_actual'] = None
                            st.session_state['historial'] = []
                        st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)