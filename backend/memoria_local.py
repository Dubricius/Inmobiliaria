from langchain_ollama import OllamaLLM
from langchain_core.messages import HumanMessage, AIMessage
import google.generativeai as genai
from decouple import config
import json
import os
from datetime import datetime
from chromadb_inmuebles import InmueblesRAG
import gemini_fc as fc 
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

# ✅ Configuración del cliente de Google Gemini
genai.configure(api_key=config("GEMINI_API_KEY"))

router = APIRouter()
HISTORIALES_DIR = "historiales_usuarios"
rag = InmueblesRAG()

# ==========================================
# LÓGICA PURA DE IA Y RAG 
# ==========================================

def modelo_local(modelo="llama3.2:1b"):
    return OllamaLLM(model=modelo, temperature=0.1)

def clasificar_consulta(user_input: str, historial: list) -> dict:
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

# ==========================================
# GESTIÓN DE ARCHIVOS JSON (HISTORIAL)
# ==========================================

def get_chats_file(telefono: str) -> str:
    if not os.path.exists(HISTORIALES_DIR):
        os.makedirs(HISTORIALES_DIR)
    return os.path.join(HISTORIALES_DIR, f"historial_chats_{telefono}.json")

def leer_historial(telefono: str) -> dict:
    ruta = get_chats_file(telefono)
    if not os.path.exists(ruta):
        return {}
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)

def guardar_historial(telefono: str, datos: dict):
    ruta = get_chats_file(telefono)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

# ==========================================
# RUTAS API BÁSICAS DE HISTORIAL
# ==========================================

@router.get("/api/historial/{telefono}")
def obtener_chats(telefono: str):
    return leer_historial(telefono)

# ✨ LA CLAVE: El clon exacto de tu función de Streamlit
@router.post("/api/historial/{telefono}/nuevo")
def api_crear_nuevo_chat(telefono: str):
    historial = leer_historial(telefono)
    
    # Genera el ID y la fecha
    chat_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    titulo = f"Chat {len(historial) + 1}"
    fecha_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    nuevo_chat = {
        "titulo": titulo,
        "fecha": fecha_str,
        "mensajes": []
    }
    
    historial[chat_id] = nuevo_chat
    guardar_historial(telefono, historial)
    
    return {"exito": True, "chat_id": chat_id, "chat_data": nuevo_chat}


@router.delete("/api/historial/{telefono}/{chat_id}")
def borrar_chat(telefono: str, chat_id: str):
    historial = leer_historial(telefono)
    if chat_id in historial:
        del historial[chat_id]
        guardar_historial(telefono, historial)
        return {"exito": True, "mensaje": "Chat eliminado"}
    raise HTTPException(status_code=404, detail="Chat no encontrado")


# ==========================================
# RUTAS API DE CONVERSACIÓN Y BÚSQUEDA
# ==========================================

class PeticionChat(BaseModel):
    telefono: str
    chat_id: str | None = None
    mensaje: str
    historial: list
    modelo: str
    email: str

@router.post("/api/chat")
def api_enviar_chat(req: PeticionChat):
    chat_id = req.chat_id
    if not chat_id:
        chat_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        nuevo_chat = {"titulo": f"{req.mensaje[:20]}...", "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"), "mensajes": []}
        historial_datos = leer_historial(req.telefono)
        historial_datos[chat_id] = nuevo_chat
        guardar_historial(req.telefono, historial_datos)

    mensajes_reconstruidos = [HumanMessage(content=m["content"]) if m["role"] == "user" else AIMessage(content=m["content"]) for m in req.historial]
    
    clasificacion = clasificar_consulta(req.mensaje, mensajes_reconstruidos)
    historial_texto = "\n".join([f"{'Humano' if m['role']=='user' else 'Bot'}: {m['content']}" for m in req.historial])
    prompt = f"HISTORIAL:\n{historial_texto}\n\nUSUARIO: {req.mensaje}" 

    if clasificacion['tipo'] == 'busqueda_inmueble':
        inmuebles = rag.buscar_semantica(req.mensaje, n_results=3)
        if inmuebles:
            inm_texto = "\n".join([f"- {i['metadata']['tipo_inmueble']} en {i['metadata']['ubicacion']}: {i['metadata']['precio']}€ | Contacto: {i['metadata']['contacto']}" for i in inmuebles])
            
            prompt = f"""El usuario ha dicho: "{req.mensaje}"
                        La base de datos ha devuelto estas posibles coincidencias:
                        {inm_texto}

                        TU TAREA:
                        1. Revisa si los inmuebles devueltos coinciden DE VERDAD con la ciudad, zona o características que pide el usuario.
                        2. Si el usuario pide una ciudad específica (ej. Melilla) y en la lista hay inmuebles de otras ciudades (ej. Madrid, Sevilla), DESCÁRTALOS y NO se los menciones.
                        3. Muestra únicamente los inmuebles que superen tu filtro. Sé amable y conversacional.
                        """
    
    try:
        if "FC" in req.modelo:
            respuesta_texto = fc.procesar_mensaje_fc(req.mensaje, mensajes_reconstruidos, req.email)
        elif "Local" in req.modelo:
            llm = OllamaLLM(model="llama3.2:1b", temperature=0.1)
            respuesta_texto = llm.invoke(prompt)
        else:
            modelo_name = "gemma-3-27b-it" if "extenso" in req.modelo else "gemini-2.5-flash"
            modelo_gemini = genai.GenerativeModel(modelo_name)
            respuesta_texto = modelo_gemini.generate_content(prompt).text
    except Exception as e:
        respuesta_texto = f"Lo siento, hubo un problema al generar la respuesta: {e}"

    historial_datos = leer_historial(req.telefono)
    if chat_id in historial_datos:
        historial_datos[chat_id]["mensajes"].append({"role": "user", "content": req.mensaje})
        historial_datos[chat_id]["mensajes"].append({"role": "ai", "content": respuesta_texto})
        guardar_historial(req.telefono, historial_datos)

    return {"respuesta": respuesta_texto, "chat_id": chat_id}


class PeticionBuscar(BaseModel):
    telefono: str
    chat_id: str | None = None
    operacion: str
    tipo: str
    zona: str
    habitaciones: int
    banos: int
    metrosMin: int
    metrosMax: int
    precioMin: int
    precioMax: int
    modelo: str

@router.post("/api/buscar")
def api_buscar(req: PeticionBuscar):
    chat_id = req.chat_id
    if not chat_id:
        chat_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        nuevo_chat = {"titulo": f"Búsqueda {req.tipo} {req.zona}", "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"), "mensajes": []}
        historial_datos = leer_historial(req.telefono)
        historial_datos[chat_id] = nuevo_chat
        guardar_historial(req.telefono, historial_datos)

    mensaje_usuario = f"Buscando {req.tipo}s en {req.zona} para {req.operacion} (Max: {req.precioMax}€)..."
    inmuebles = rag.buscar_con_filtros(req.operacion, req.tipo, req.zona, req.habitaciones, req.banos, req.metrosMin, req.metrosMax, req.precioMin, req.precioMax)
    
    if inmuebles:
        inm_texto = "\n".join([f"- {i['metadata']['tipo_inmueble']} en {i['metadata']['ubicacion']}: {i['metadata']['precio']}€ | Contacto: {i['metadata']['contacto']}" for i in inmuebles])
        respuesta = f"He encontrado estos inmuebles con tus filtros:\n{inm_texto}"
    else:
        respuesta = "Lo siento, no he encontrado ningún inmueble que coincida exactamente con esos filtros."
    
    historial_datos = leer_historial(req.telefono)
    if chat_id in historial_datos:
        historial_datos[chat_id]["mensajes"].append({"role": "user", "content": mensaje_usuario})
        historial_datos[chat_id]["mensajes"].append({"role": "ai", "content": respuesta})
        guardar_historial(req.telefono, historial_datos)

    return {"respuesta": respuesta, "chat_id": chat_id}