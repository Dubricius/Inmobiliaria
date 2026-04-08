import json
import os
from datetime import datetime
import google.generativeai as genai
from decouple import config

# Configurar cliente de Gemini
genai.configure(api_key=config("GEMINI_API_KEY"))

ARCHIVO_ALERTAS = "alertas_inmuebles.json"

# ==========================================
# 1. FUNCIÓN MATEMÁTICA BASE
# ==========================================
def calcular_hipoteca_base(precio_total: float, entrada: float, anios: int, interes_anual: float) -> str:
    capital_pendiente = precio_total - entrada
    if capital_pendiente <= 0:
        return "El pago inicial cubre o supera el precio total."
    
    interes_mensual = (interes_anual / 100) / 12
    meses = anios * 12
    
    if interes_mensual == 0:
        cuota = capital_pendiente / meses
    else:
        cuota = capital_pendiente * (interes_mensual * (1 + interes_mensual)**meses) / ((1 + interes_mensual)**meses - 1)
        
    return f"Para un préstamo de {capital_pendiente}€ a {anios} años al {interes_anual}%, la cuota es de {round(cuota, 2)}€."

# ==========================================
# 2. EJECUCIÓN Y FLUJO DE COMUNICACIÓN
# ==========================================
def procesar_mensaje_fc(mensaje_usuario: str, historial_previo: list, email_usuario: str) -> str:
    
    # --- Definimos las herramientas de Gemini ---
    # Gemini lee el texto ("docstring") para saber cuándo usar la herramienta
    
    def registrar_alerta(tipo_operacion: str, tipo_inmueble: str, zona: str, precio_maximo: int) -> str:
        """Registra una alerta para notificar al usuario cuando se añada un inmueble que cumpla sus requisitos.
        Args:
            tipo_operacion: Operación deseada (Compra o Alquiler).
            tipo_inmueble: El tipo de vivienda (Piso o Casa).
            zona: Zona, ciudad o barrio (ej: 'Madrid - Centro').
            precio_maximo: Presupuesto máximo del usuario.
        """
        alerta = {
            "id_alerta": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "email": email_usuario, # Inyectamos el email de la sesión directamente
            "criterios": {
                "tipo_operacion": tipo_operacion, "tipo_inmueble": tipo_inmueble,
                "zona": zona, "precio_maximo": precio_maximo
            },
            "activa": True
        }
        
        if os.path.exists(ARCHIVO_ALERTAS):
            with open(ARCHIVO_ALERTAS, "r", encoding="utf-8") as f:
                alertas = json.load(f)
        else:
            alertas = []
            
        alertas.append(alerta)
        with open(ARCHIVO_ALERTAS, "w", encoding="utf-8") as f:
            json.dump(alertas, f, indent=4, ensure_ascii=False)
            
        return f"Éxito. Se notificará a {email_usuario} si entra un {tipo_inmueble} en {zona} por menos de {precio_maximo}€."

    def consultar_fin_contrato() -> str:
        """Consulta la fecha en la que se renovará o finalizará el contrato de alquiler del usuario actual."""
        print(f"Consultando fecha de fin de contrato de {email_usuario} en Gemini..")
        return "2026-12-31"

    def calcular_hipoteca(precio_total: float, entrada: float, anios: int, interes_anual: float) -> str:
        """Calcula la cuota mensual de una hipoteca.
        Args:
            precio_total: Precio total del inmueble.
            entrada: Dinero aportado inicialmente (ahorros).
            anios: Años de duración de la hipoteca.
            interes_anual: Tasa de interés anual.
        """
        return calcular_hipoteca_base(precio_total, entrada, anios, interes_anual)

    # ------------------------------------------------------------------

    # 1. Formatear historial al estilo Gemini (solo admite 'user' y 'model')
    mensajes_gemini = []
    for msg in historial_previo[-4:]:
        role = "user" if msg.type == "human" else "model"
        mensajes_gemini.append({"role": role, "parts": [msg.content]})

    # 2. Inicializar el modelo pasándole las funciones directamente
    modelo = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        tools=[registrar_alerta, consultar_fin_contrato, calcular_hipoteca],
        system_instruction=f"Eres el Capitán Inmobiliario, un asistente experto. Tu usuario actual tiene el email: {email_usuario}. Tienes herramientas para crear alertas, consultar fechas de contratos y calcular hipotecas. Úsalas si te lo piden."
    )

    # 3. Iniciar chat activando la Magia: "Auto Function Calling"
    chat = modelo.start_chat(
        history=mensajes_gemini, 
        enable_automatic_function_calling=True # ¡Gemini ejecutará Python por nosotros!
    )

    try:
        # Enviamos el mensaje. Si requiere usar la herramienta, la ejecutará en segundo plano
        respuesta = chat.send_message(mensaje_usuario)
        return respuesta.text
    except Exception as e:
        return f"❌ Error API Gemini FC: {str(e)}"