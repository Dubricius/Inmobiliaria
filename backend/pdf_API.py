import fitz
import google.generativeai as genai
import streamlit as st
from difflib import SequenceMatcher
from decouple import config
from langchain_ollama import OllamaLLM

# ✅ NUEVA: Configuración del cliente de Google Gemini
# Recuerda que la KEY en tu .env debe ser de Google AI Studio, no de Groq
genai.configure(api_key=config("GEMINI_API_KEY"))

es_local = False   

def sacar_texto_pdf(ruta) -> str:
    documento = fitz.open(stream=ruta.read(), filetype="pdf") if hasattr(ruta, "read") else fitz.open(ruta)
    texto = ""
    for pagina in documento:
        texto += pagina.get_text()
    return texto

# ✅ Se ha eliminado el parámetro "client" ya que Gemini se configura globalmente
def resumir_texto(texto_entrada, nombre_modelo, es_local):
    try:
        prompt = f"Resúmeme este texto...\n\n{texto_entrada}"
        if es_local:
            return nombre_modelo.invoke(prompt)

        # ✅ NUEVA: Llamada correcta a Gemini
        modelo_gemini = genai.GenerativeModel(nombre_modelo)
        respuesta = modelo_gemini.generate_content(prompt)
        return respuesta.text
    except Exception as e:
        return f"Error en el resumen: {e}"

def preguntar(fichero_tema, pregunta, nombre_modelo, es_local):
    try:
        prompt = f"Contexto: {fichero_tema}\n\nPregunta: {pregunta}"
        if es_local:
            return nombre_modelo.invoke(prompt)

        # ✅ NUEVA: Llamada correcta a Gemini
        modelo_gemini = genai.GenerativeModel(nombre_modelo)
        respuesta = modelo_gemini.generate_content(prompt)
        return respuesta.text
    except Exception as e:
        return f"Error al preguntar: {e}"

def detectar_clausulas_peligrosas(texto, nombre_modelo, es_local):
    prompt = (
        "Eres un asistente legal especializado en contratos inmobiliarios. "
        "Analiza el texto del contrato y devuelve:\n"
        "1. Cláusulas abusivas o riesgosas (con breve explicación)\n"
        "2. Falta de información importante\n"
        "3. Consejos o alternativas más seguras\n\n"
        f"Texto del contrato:\n{texto}"
    )
    try:
        if es_local:
            return nombre_modelo.invoke(prompt)

        # ✅ NUEVA: Llamada correcta a Gemini
        modelo_gemini = genai.GenerativeModel(nombre_modelo)
        respuesta = modelo_gemini.generate_content(prompt)
        return respuesta.text
    except Exception as e:
        return f"Error al analizar cláusulas: {e}"

def comparar_pdfs_texto(texto_a, texto_b, nombre_modelo, es_local):
    sm = SequenceMatcher(None, texto_a, texto_b)
    ratio = sm.ratio()

    prompt = (
        "Compara estos dos contratos y explica las diferencias clave, "
        "nuevas cláusulas, y cambios que puedan implicar riesgo para el comprador o arrendatario.\n\n"
        f"Contrato A:\n{texto_a}\n\nContrato B:\n{texto_b}"
    )
    try:
        if es_local:
            return {
                "similarity_ratio": ratio,
                "semantic_diff": nombre_modelo.invoke(prompt)
            }

        # ✅ NUEVA: Llamada correcta a Gemini
        modelo_gemini = genai.GenerativeModel(nombre_modelo)
        respuesta = modelo_gemini.generate_content(prompt)
        semantic_diff = respuesta.text
    except Exception as e:
        semantic_diff = f"Error al comparar: {e}"

    return {
        "similarity_ratio": ratio,
        "semantic_diff": semantic_diff
    }

def lector_pdf(pdf_entrada):
    def load_css(file_name):
        with open(file_name, encoding="utf-8") as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    
    load_css('pdf_API.css')
    
    uploaded_files = st.file_uploader("📤 Sube uno o dos documentos PDF", type="pdf", accept_multiple_files=True)

    col1, col2 = st.columns([2.5, 1])
    
    with col2:
        st.markdown('<div class="config-panel">', unsafe_allow_html=True)
        st.markdown("### 🤖 Configuración de Modelo")
        
        modelos_api = ["Modelo por defecto", "Modelo rápido", "Modelo extenso"]
        modelo_seleccionado = st.selectbox("", modelos_api, key="modelo_pdf", label_visibility="collapsed")

        match modelo_seleccionado:
            case "Modelo por defecto":
                es_local = True
                llm = OllamaLLM(model="llama3.2:1b", temperature=0.1)
                modelo = llm
            case "Modelo rápido":
                modelo = "gemini-2.5-flash"
                es_local = False
            case "Modelo extenso":
                modelo = "gemma-3-27b-it"
                es_local = False
        
        st.markdown('</div>', unsafe_allow_html=True)

    with col1:
        if len(uploaded_files) <= 2:
            textos = [sacar_texto_pdf(f) for f in uploaded_files]

            for i, texto in enumerate(textos):
                with st.expander(f"📖 Ver contenido del Documento {i + 1}"):
                    st.text_area(f"Contenido del documento {i+1}", texto[:600] + "..." if len(texto) > 600 else texto, height=200, key=f"texto_{i}")

            if len(uploaded_files) > 0:
                st.markdown("<br>", unsafe_allow_html=True)

            if len(uploaded_files) == 1:
                if st.button("📝 Resumir PDF", use_container_width=True):
                    with st.spinner("🔍 Analizando documento..."):
                        # ✅ Llamada actualizada sin el parámetro CLIENT
                        resumen = resumir_texto(textos[0], modelo, es_local)
                    st.markdown("### ✨ Resumen del documento")
                    st.success(resumen)
                    st.session_state["resumen_pdf"] = resumen

            if len(uploaded_files) == 2:
                pdf_elegido = st.selectbox("📂 Seleccionar documento para analizar", ["Primer documento", "Segundo documento"], key="pdf_select")
                if st.button("📝 Resumir PDF", use_container_width=True):
                    with st.spinner("🔍 Analizando documento..."):
                        if pdf_elegido == "Primer documento":
                            resumen = resumir_texto(textos[0], modelo, es_local)
                        else:
                            resumen = resumir_texto(textos[1], modelo, es_local)
                    st.markdown("### ✨ Resumen del documento")
                    st.success(resumen)
                    st.session_state["resumen_pdf"] = resumen
                
            if len(uploaded_files) > 0:
                st.markdown("<br>", unsafe_allow_html=True)
                
            if len(uploaded_files) == 1:
                if st.button("⚠️ Detectar cláusulas peligrosas", use_container_width=True):
                    with st.spinner("🔍 Analizando cláusulas..."):
                        analisis = detectar_clausulas_peligrosas(textos[0], modelo, es_local)
                    st.markdown("### 🚨 Cláusulas detectadas")
                    st.warning(analisis)

            if len(uploaded_files) == 2:
                if st.button("⚠️ Detectar cláusulas peligrosas", use_container_width=True):
                    with st.spinner("🔍 Analizando cláusulas..."):
                        if pdf_elegido == "Primer documento":
                            analisis = detectar_clausulas_peligrosas(textos[0], modelo, es_local)
                        else:
                            analisis = detectar_clausulas_peligrosas(textos[1], modelo, es_local)
                            
                    st.markdown("### 🚨 Cláusulas detectadas")
                    st.warning(analisis)

            if len(uploaded_files) > 0:
                st.markdown("<br>", unsafe_allow_html=True)

            if len(uploaded_files) == 1:
                pregunta = st.text_input("❓ Haz una pregunta sobre el PDF", placeholder="Escribe tu pregunta aquí...", key="pregunta_1")
                if st.button("🔍 Preguntar sobre el PDF", use_container_width=True) and pregunta:
                    with st.spinner("🤔 Buscando respuesta..."):
                        contexto = st.session_state.get("resumen_pdf", textos[0])
                        respuesta = preguntar(contexto, pregunta, modelo, es_local)
                    st.markdown("### 💡 Respuesta")
                    st.info(respuesta)

            if len(uploaded_files) == 2:
                pregunta = st.text_input("❓ Haz una pregunta sobre el PDF", placeholder="Escribe tu pregunta aquí...", key="pregunta_2")
                if pdf_elegido == "Primer documento":
                    if st.button("🔍 Preguntar sobre el PDF", use_container_width=True) and pregunta:
                        with st.spinner("🤔 Buscando respuesta..."):
                            contexto = st.session_state.get("resumen_pdf", textos[0])
                            respuesta = preguntar(contexto, pregunta, modelo, es_local)
                        st.markdown("### 💡 Respuesta")
                        st.info(respuesta)
                else:
                    if st.button("🔍 Preguntar sobre el PDF", use_container_width=True) and pregunta:
                        with st.spinner("🤔 Buscando respuesta..."):
                            contexto = st.session_state.get("resumen_pdf", textos[1])
                            respuesta = preguntar(contexto, pregunta, modelo, es_local)
                        st.markdown("### 💡 Respuesta")
                        st.info(respuesta)

            if len(uploaded_files) > 0:
                st.markdown("<br>", unsafe_allow_html=True)

            if len(uploaded_files) == 2 and st.button("🔄 Comparar dos contratos", use_container_width=True):
                with st.spinner("⚖️ Comparando documentos..."):
                    comparacion = comparar_pdfs_texto(textos[0], textos[1], modelo, es_local)
                st.markdown("### 📊 Comparación entre contratos")
                col1, col2 = st.columns([1, 3])
                with col1:
                    st.metric("📈 Similitud", f"{comparacion['similarity_ratio']:.2%}")
                with col2:
                    st.info(comparacion["semantic_diff"])
        
        else:
            st.error("⛔ No se permiten más de 2 documentos")