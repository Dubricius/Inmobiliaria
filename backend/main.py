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

# ── MODELOS DE DATOS (PYDANTIC) ──
class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    telefono: str
    email: str
    password: str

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

# ── RUTAS PRINCIPALES Y DE USUARIOS ──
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
            
    for ciudad in ubicaciones:
        ubicaciones[ciudad] = sorted(list(ubicaciones[ciudad]))
        
    return {"exito": True, "datos": ubicaciones}

@app.get("/api/buzon/{telefono}")
def obtener_buzon(telefono: str):
    todos_inmuebles = inmuebles_rag.obtener_todos()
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

# ── ENDPOINTS DE MENSAJERÍA Y AGENTES ──
@app.get("/api/chat-propietario/inmueble/{telefono}")
def obtener_inmueble(telefono: str):
    inmueble = ca.obtener_inmueble_de_propietario(telefono)
    if inmueble:
        return {"exito": True, "inmueble": inmueble}
    return {"exito": False, "mensaje": "Este teléfono no tiene inmuebles publicados."}

@app.get("/api/chat-propietario/mensajes/{mi_tel}/{otro_tel}")
def obtener_mensajes(mi_tel: str, otro_tel: str):
    mn.marcar_como_leidos(mi_tel, otro_tel, mi_tel) 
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

# ── ARRANQUE DEL SERVIDOR ──
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)