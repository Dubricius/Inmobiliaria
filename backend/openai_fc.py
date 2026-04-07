import json
import os
from datetime import datetime
from openai import OpenAI
from decouple import config

# Configurar cliente de OpenAI
client = OpenAI(api_key=config("OPENAI_API_KEY"))

ARCHIVO_ALERTAS = "alertas_inmuebles.json"

# ==========================================
# 1. FUNCIONES REALES DE PYTHON
# ==========================================

def registrar_alerta_inmueble(email: str, tipo_operacion: str, tipo_inmueble: str, zona: str, precio_maximo: int) -> str:
    """Función 1: Guarda una alerta en JSON."""
    alerta = {
        "id_alerta": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "email": email,
        "criterios": {
            "tipo_operacion": tipo_operacion,
            "tipo_inmueble": tipo_inmueble,
            "zona": zona,
            "precio_maximo": precio_maximo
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
        
    return f"Éxito: Alerta guardada para {email}. Se notificará si entra un {tipo_inmueble} en {zona} por menos de {precio_maximo}€."

def calcular_hipoteca(precio_total: float, entrada: float, anios: int, interes_anual: float) -> str:
    """Función 2: Calcula la cuota mensual de una hipoteca."""
    capital_pendiente = precio_total - entrada
    if capital_pendiente <= 0:
        return "El pago inicial cubre o supera el precio total del inmueble. No se necesita hipoteca."
    
    interes_mensual = (interes_anual / 100) / 12
    meses = anios * 12
    
    if interes_mensual == 0:
        cuota = capital_pendiente / meses
    else:
        cuota = capital_pendiente * (interes_mensual * (1 + interes_mensual)**meses) / ((1 + interes_mensual)**meses - 1)
        
    return f"Resultado del cálculo: Para un préstamo de {capital_pendiente}€ a {anios} años con un interés del {interes_anual}%, la cuota mensual aproximada es de {round(cuota, 2)}€."

# ==========================================
# 2. DEFINICIÓN DE HERRAMIENTAS PARA OPENAI
# ==========================================

tools = [
    {
        "type": "function",
        "function": {
            "name": "registrar_alerta_inmueble",
            "description": "Registra una alerta para notificar al usuario cuando se añada un inmueble que cumpla sus requisitos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tipo_operacion": {
                        "type": "string",
                        "enum": ["Compra", "Alquiler"],
                        "description": "Operación deseada (Compra o Alquiler)."
                    },
                    "tipo_inmueble": {
                        "type": "string",
                        "enum": ["Piso", "Casa"],
                        "description": "El tipo de vivienda."
                    },
                    "zona": {
                        "type": "string",
                        "description": "Zona, ciudad o barrio (ej: 'Madrid - Centro')."
                    },
                    "precio_maximo": {
                        "type": "integer",
                        "description": "Presupuesto máximo del usuario."
                    }
                },
                "required": ["tipo_operacion", "tipo_inmueble", "zona", "precio_maximo"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_hipoteca",
            "description": "Calcula la cuota mensual de una hipoteca basada en el precio, la entrada aportada, los años y el interés.",
            "parameters": {
                "type": "object",
                "properties": {
                    "precio_total": {
                        "type": "number",
                        "description": "Precio total del inmueble."
                    },
                    "entrada": {
                        "type": "number",
                        "description": "Dinero aportado inicialmente (ahorros)."
                    },
                    "anios": {
                        "type": "integer",
                        "description": "Años de duración de la hipoteca."
                    },
                    "interes_anual": {
                        "type": "number",
                        "description": "Tasa de interés anual (ej: 3.5)."
                    }
                },
                "required": ["precio_total", "entrada", "anios", "interes_anual"],
            },
        }
    }
]

# ==========================================
# 3. EJECUCIÓN Y FLUJO DE COMUNICACIÓN
# ==========================================

def procesar_mensaje_fc(mensaje_usuario: str, historial_previo: list, email_usuario: str) -> str:
    """
    Envía el contexto a OpenAI. Si OpenAI detecta que debe usar una herramienta,
    la ejecuta y luego genera una respuesta natural basada en el resultado.
    """
    # 1. Preparar el contexto inicial
    mensajes = [
        {"role": "system", "content": f"Eres un asistente inmobiliario avanzado. Tu usuario actual tiene el email: {email_usuario}. Si te pide que le avises sobre inmuebles que no tenemos, usa la herramienta registrar_alerta_inmueble (NO le pidas su correo, ya lo sabes). Si te pide calcular una hipoteca, usa calcular_hipoteca."}
    ]
    
    # Añadir un poco de historial para contexto
    for msg in historial_previo[-4:]:
        role = "user" if msg.type == "human" else "assistant"
        mensajes.append({"role": role, "content": msg.content})
        
    mensajes.append({"role": "user", "content": mensaje_usuario})

    # 2. Primera llamada a OpenAI
    respuesta = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=mensajes,
        tools=tools,
        tool_choice="auto",
    )

    mensaje_respuesta = respuesta.choices[0].message

    # 3. Comprobar si el modelo quiere usar una función (Function Calling)
    if mensaje_respuesta.tool_calls:
        mensajes.append(mensaje_respuesta) # Añadimos la intención de llamada al historial
        
        for tool_call in mensaje_respuesta.tool_calls:
            nombre_funcion = tool_call.function.name
            argumentos = json.loads(tool_call.function.arguments)
            
            # Ejecutar la función correspondiente en Python
            if nombre_funcion == "registrar_alerta_inmueble":
                # Le inyectamos el email de la sesión a escondidas del LLM
                resultado = registrar_alerta_inmueble(
                    email=email_usuario,
                    tipo_operacion=argumentos.get("tipo_operacion", "Compra"),
                    tipo_inmueble=argumentos.get("tipo_inmueble", "Piso"),
                    zona=argumentos.get("zona", "Desconocida"),
                    precio_maximo=argumentos.get("precio_maximo", 0)
                )
            elif nombre_funcion == "calcular_hipoteca":
                resultado = calcular_hipoteca(
                    precio_total=argumentos.get("precio_total", 0),
                    entrada=argumentos.get("entrada", 0),
                    anios=argumentos.get("anios", 30),
                    interes_anual=argumentos.get("interes_anual", 3.0)
                )
                
            # Devolver el resultado de la función a OpenAI
            mensajes.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(resultado)
            })
            
        # 4. Segunda llamada para que OpenAI redacte la respuesta final natural
        segunda_respuesta = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=mensajes
        )
        return segunda_respuesta.choices[0].message.content
        
    else:
        # Si no se usó Function Calling, devolver la respuesta normal
        return mensaje_respuesta.content