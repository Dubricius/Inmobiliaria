import json
import os
from datetime import datetime

DIRECTORIO = "historiales_usuarios_negociacion"


def _asegurar_directorio():
    if not os.path.exists(DIRECTORIO):
        os.makedirs(DIRECTORIO)


def _nombre_archivo(t1: str, t2: str) -> str:
    """Nombre de archivo único para el chat entre dos teléfonos (orden alfabético)."""
    clave = "_".join(sorted([t1.strip(), t2.strip()]))
    return os.path.join(DIRECTORIO, f"chat_{clave}.json")


def guardar_mensaje(t1: str, t2: str, remitente: str, texto: str):
    """Guarda un mensaje en disco."""
    _asegurar_directorio()
    ruta = _nombre_archivo(t1, t2)

    historial = obtener_historial(t1, t2)
    historial.append({
        "remitente": remitente,
        "texto": texto,
        "hora": datetime.now().strftime("%H:%M"),
        "timestamp": datetime.now().isoformat(),
        "leido_por": [remitente],   # el remitente siempre ha "leído" su propio mensaje
    })

    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(historial, f, ensure_ascii=False, indent=2)


def obtener_historial(t1: str, t2: str) -> list:
    """Lee el historial completo de un chat desde disco."""
    ruta = _nombre_archivo(t1, t2)
    if not os.path.exists(ruta):
        return []
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def marcar_como_leidos(t1: str, t2: str, telefono: str):
    """Marca todos los mensajes del chat como leídos por 'telefono'."""
    _asegurar_directorio()
    ruta = _nombre_archivo(t1, t2)
    historial = obtener_historial(t1, t2)
    if not historial:
        return

    cambiado = False
    for msg in historial:
        if telefono not in msg.get("leido_por", []):
            msg["leido_por"].append(telefono)
            cambiado = True

    if cambiado:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(historial, f, ensure_ascii=False, indent=2)


def contar_no_leidos(mi_telefono: str, otro_telefono: str) -> int:
    """Cuenta mensajes no leídos por 'mi_telefono' en un chat."""
    historial = obtener_historial(mi_telefono, otro_telefono)
    return sum(
        1 for msg in historial
        if mi_telefono not in msg.get("leido_por", [])
    )


def obtener_conversaciones_de(telefono: str) -> list:
    """
    Devuelve todas las conversaciones que involucran a 'telefono'.
    Cada entrada: {otro_telefono, ultimo_mensaje, hora, no_leidos}
    """
    _asegurar_directorio()
    conversaciones = []

    for archivo in os.listdir(DIRECTORIO):
        if not archivo.startswith("chat_") or not archivo.endswith(".json"):
            continue

        # Extraer los dos teléfonos del nombre del archivo
        nombre = archivo[len("chat_"):-len(".json")]
        partes = nombre.split("_")
        if len(partes) != 2:
            continue

        t_a, t_b = partes
        if telefono not in (t_a, t_b):
            continue

        otro = t_b if telefono == t_a else t_a
        historial = obtener_historial(telefono, otro)
        if not historial:
            continue

        ultimo = historial[-1]
        no_leidos = contar_no_leidos(telefono, otro)

        conversaciones.append({
            "otro_telefono": otro,
            "ultimo_mensaje": ultimo["texto"][:50] + ("..." if len(ultimo["texto"]) > 50 else ""),
            "hora": ultimo["hora"],
            "no_leidos": no_leidos,
        })

    # Ordenar por hora descendente (más reciente primero)
    conversaciones.sort(key=lambda x: x["hora"], reverse=True)
    return conversaciones