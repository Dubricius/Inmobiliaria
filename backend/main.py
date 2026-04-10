# /backend/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from decouple import config
import uvicorn

import google.generativeai as genai
from langchain_ollama import OllamaLLM

from chromadb_usuarios import UsuariosRAG
from chromadb_inmuebles import InmueblesRAG
import gemini_fc as fc
import mensajes_negociacion as mn
import crewai_agentes as ca

from fastapi import File, UploadFile
import memoria_local
import pdf_API as pdf_api

app = FastAPI(title="API HogarFeliz")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(memoria_local.router)

usuarios_rag = UsuariosRAG()
inmuebles_rag = InmueblesRAG()
genai.configure(api_key=config("GEMINI_API_KEY"))

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    telefono: str
    email: str
    password: str

class ChatRequest(BaseModel):
    mensaje: str
    historial: list
    modelo: str
    email: str

class BuscarRequest(BaseModel):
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

class EnviarMensajeReq(BaseModel):
    mi_tel: str
    otro_tel: str
    texto: str

class FormalizarReq(BaseModel):
    mensaje_informal: str
    inmueble: dict

class OfertaReq(BaseModel):
    historial: list
    inmueble: dict
    objetivo: str

class PdfAccionReq(BaseModel):
    texto: str
    modelo: str

class PdfPreguntaReq(BaseModel):
    texto: str
    pregunta: str
    modelo: str

class PdfCompararReq(BaseModel):
    texto_a: str
    texto_b: str
    modelo: str

@app.get("/api/config")
def get_config():
    return {"bot_name": "Capitán Inmobiliario", "primary_color": "#546B41", "secondary_color": "#99AD7A"}

@app.post("/api/login")
def login(req: LoginRequest):
    resultado = usuarios_rag.autenticar(req.username, req.password)
    return {"exito": resultado['exito'], "usuario": resultado.get('usuario'), "mensaje": resultado.get('mensaje')}

@app.post("/api/register")
def register(req: RegisterRequest):
    resultado = usuarios_rag.registrar_usuario(req.username, req.telefono, req.email, req.password)
    return {"exito": resultado['exito'], "usuario": resultado.get('usuario'), "mensaje": resultado.get('mensaje')}

@app.post("/api/chat")
def chat_asistente(req: ChatRequest):
    if req.modelo == "✨ Asistente Experto (OpenAI FC)":
        class MockMsg:
            def __init__(self, role, content):
                self.type = "human" if role == "user" else "ai"
                self.content = content
        historial_mock = [MockMsg(m["role"], m["content"]) for m in req.historial]
        try:
            respuesta = fc.procesar_mensaje_fc(req.mensaje, historial_mock, req.email)
            return {"respuesta": respuesta}
        except Exception as e:
            return {"respuesta": f"❌ Error API OpenAI: {str(e)}"}

    inmuebles = inmuebles_rag.buscar_semantica(req.mensaje, n_results=3)
    contexto = ""
    if inmuebles:
        contexto = "📋 INMUEBLES ENCONTRADOS EN BASE DE DATOS:\n" + "\n".join([inmuebles_rag.formatear_resultado(i) for i in inmuebles])
    
    prompt = f"Eres el Capitán Inmobiliario, un asesor experto.\nMensaje del usuario: {req.mensaje}\n{contexto}\nInstrucciones: Si hay inmuebles encontrados, preséntalos de forma amigable (incluyendo el contacto). Si es una pregunta general, responde con amabilidad."

    try:
        if req.modelo == "Modelo rápido":
            modelo = genai.GenerativeModel("gemini-2.5-flash")
            respuesta = modelo.generate_content(prompt).text
        elif req.modelo == "Modelo extenso":
            modelo = genai.GenerativeModel("gemma-3-27b-it")
            respuesta = modelo.generate_content(prompt).text
        else:
            llm = OllamaLLM(model="llama3.2:1b", temperature=0.1)
            respuesta = llm.invoke(prompt)
        return {"respuesta": respuesta}
    except Exception as e:
        return {"respuesta": f"❌ Error IA: {str(e)}"}

@app.post("/api/buscar")
def buscar_inmuebles(req: BuscarRequest):
    inmuebles = inmuebles_rag.buscar_con_filtros(
        tipo_operacion=req.operacion, tipo_vivienda=req.tipo, zona=req.zona,
        habitaciones=req.habitaciones, banios=req.banos, metros_min=req.metrosMin, 
        metros_max=req.metrosMax, precio_min=req.precioMin, precio_max=req.precioMax
    )
    if not inmuebles:
        return {"respuesta": "No he encontrado ningún inmueble con esos filtros exactos. ¿Podrías ampliar la búsqueda?"}
        
    contexto = "\n".join([inmuebles_rag.formatear_resultado(i) for i in inmuebles])
    prompt = f"He encontrado {len(inmuebles)} inmuebles:\n{contexto}\nResume estas opciones de forma atractiva."
    try:
        if req.modelo == "Modelo rápido":
            modelo = genai.GenerativeModel("gemini-2.5-flash")
            respuesta = modelo.generate_content(prompt).text
        elif req.modelo == "Modelo extenso":
            modelo = genai.GenerativeModel("gemma-3-27b-it")
            respuesta = modelo.generate_content(prompt).text
        elif req.modelo == "✨ Asistente Experto (OpenAI FC)":
            # Aquí llamamos a la lógica de Function Calling que montamos
            respuesta_obj = fc.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": "Eres un asesor experto."}, {"role": "user", "content": prompt}]
            )
            respuesta = respuesta_obj.choices[0].message.content
        else:
            llm = OllamaLLM(model="llama3.2:1b", temperature=0.1)
            respuesta = llm.invoke(prompt)
        return {"respuesta": respuesta}
    except Exception as e:
        return {"respuesta": f"❌ Error IA: {str(e)}"}

# Endpoint para obtener ciudades y zonas dinámicamente desde ChromaDB
@app.get("/api/ubicaciones")
def obtener_ubicaciones():
    todos_inmuebles = inmuebles_rag.obtener_todos()
    ubicaciones = {}
    
    for inm in todos_inmuebles:
        meta = inm.get("metadata", {})
        ciudad = meta.get("ciudad")
        zona = meta.get("zona")
        
        if ciudad and zona:
            if ciudad not in ubicaciones:
                ubicaciones[ciudad] = set()
            ubicaciones[ciudad].add(zona)
            
    # Convertir los sets a listas ordenadas para enviarlos por JSON
    for ciudad in ubicaciones:
        ubicaciones[ciudad] = sorted(list(ubicaciones[ciudad]))
        
    return {"exito": True, "datos": ubicaciones}

# Endpoint para el Buzón de Notificaciones
@app.get("/api/buzon/{telefono}")
def obtener_buzon(telefono: str):
    todos_inmuebles = inmuebles_rag.obtener_todos()
    # Comprobar si el usuario tiene algún inmueble publicado
    tengo_inmueble = any(telefono in str(r["metadata"].get("contacto", "")) for r in todos_inmuebles)
    
    if not tengo_inmueble:
        return {"tengo_inmueble": False, "conversaciones": [], "total_no_leidos": 0, "inmueble": None}
        
    conversaciones = mn.obtener_conversaciones_de(telefono)
    total_no_leidos = sum(c["no_leidos"] for c in conversaciones)
    
    inmueble_prop = next((r["metadata"] for r in todos_inmuebles if telefono in str(r["metadata"].get("contacto", ""))), None)
    
    return {
        "tengo_inmueble": True, 
        "conversaciones": conversaciones, 
        "total_no_leidos": total_no_leidos,
        "inmueble": inmueble_prop
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
    # ── ENDPOINTS DE MENSAJERÍA Y AGENTES ──

@app.get("/api/chat-propietario/inmueble/{telefono}")
def obtener_inmueble(telefono: str):
    inmueble = ca.obtener_inmueble_de_propietario(telefono)
    if inmueble:
        return {"exito": True, "inmueble": inmueble}
    return {"exito": False, "mensaje": "Este teléfono no tiene inmuebles publicados."}

@app.get("/api/chat-propietario/mensajes/{mi_tel}/{otro_tel}")
def obtener_mensajes(mi_tel: str, otro_tel: str):
    mn.marcar_como_leidos(mi_tel, otro_tel, mi_tel) # Los marcamos como leídos
    return mn.obtener_historial(mi_tel, otro_tel)

@app.post("/api/chat-propietario/enviar")
def enviar_mensaje(req: EnviarMensajeReq):
    mn.guardar_mensaje(req.mi_tel, req.otro_tel, req.mi_tel, req.texto)
    return {"exito": True}

@app.post("/api/agentes/formalizar")
def formalizar_mensaje(req: FormalizarReq):
    try:
        resultado = ca.flujo_formalizar(req.mensaje_informal, req.inmueble)
        return {"exito": True, "resultado": resultado}
    except Exception as e:
        return {"exito": False, "error": str(e)}

@app.post("/api/agentes/oferta")
def proponer_oferta(req: OfertaReq):
    try:
        resultado = ca.flujo_proponer_oferta(req.historial, req.inmueble, req.objetivo)
        return {"exito": True, "resultado": resultado}
    except Exception as e:
        return {"exito": False, "error": str(e)}

# ── ENDPOINTS DE ANÁLISIS DE PDF ──

def instanciar_modelo(nombre_modelo: str):
    """Devuelve la instancia del LLM y un booleano indicando si es local"""
    if nombre_modelo == "Modelo por defecto":
        return OllamaLLM(model="llama3.2:1b", temperature=0.1), True
    elif nombre_modelo == "Modelo extenso":
        return genai.GenerativeModel("gemma-3-27b-it"), False 
    else:
        return genai.GenerativeModel("gemini-2.5-flash"), False

@app.post("/api/pdf/extraer")
async def extraer_pdf(archivos: list[UploadFile] = File(...)):
    textos = []
    for archivo in archivos:
        contenido = await archivo.read()
        texto = pdf_api.sacar_texto_pdf(contenido)
        textos.append(texto)
    return {"exito": True, "textos": textos}

@app.post("/api/pdf/resumir")
def resumir_pdf(req: PdfAccionReq):
    modelo_inst, es_local = instanciar_modelo(req.modelo)
    resultado = pdf_api.resumir_texto(req.texto, modelo_inst, es_local)
    return {"exito": True, "resultado": resultado}

@app.post("/api/pdf/analizar")
def analizar_pdf(req: PdfAccionReq):
    modelo_inst, es_local = instanciar_modelo(req.modelo)
    resultado = pdf_api.detectar_clausulas_peligrosas(req.texto, modelo_inst, es_local)
    return {"exito": True, "resultado": resultado}

@app.post("/api/pdf/preguntar")
def preguntar_pdf(req: PdfPreguntaReq):
    modelo_inst, es_local = instanciar_modelo(req.modelo)
    resultado = pdf_api.preguntar(req.texto, req.pregunta, modelo_inst, es_local)
    return {"exito": True, "resultado": resultado}

@app.post("/api/pdf/comparar")
def comparar_pdf(req: PdfCompararReq):
    modelo_inst, es_local = instanciar_modelo(req.modelo)
    resultado = pdf_api.comparar_pdfs_texto(req.texto_a, req.texto_b, modelo_inst, es_local)
    return {"exito": True, "resultado": resultado}