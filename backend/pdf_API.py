import fitz
import google.generativeai as genai
from difflib import SequenceMatcher

def sacar_texto_pdf(contenido_bytes) -> str:
    """Extrae el texto de los bytes de un PDF"""
    documento = fitz.open(stream=contenido_bytes, filetype="pdf")
    texto = ""
    for pagina in documento:
        texto += pagina.get_text()
    return texto

def resumir_texto(texto_entrada, modelo_instancia, es_local):
    prompt = f"Resúmeme este texto de forma estructurada y destacando los puntos clave...\n\n{texto_entrada}"
    try:
        if es_local:
            return modelo_instancia.invoke(prompt)
        return modelo_instancia.generate_content(prompt).text
    except Exception as e:
        return f"Error en el resumen: {e}"

def preguntar(fichero_tema, pregunta, modelo_instancia, es_local):
    prompt = f"Contexto del contrato:\n{fichero_tema}\n\nPregunta del usuario: {pregunta}"
    try:
        if es_local:
            return modelo_instancia.invoke(prompt)
        return modelo_instancia.generate_content(prompt).text
    except Exception as e:
        return f"Error al preguntar: {e}"

def detectar_clausulas_peligrosas(texto, modelo_instancia, es_local):
    prompt = (
        "Eres un asistente legal experto en contratos inmobiliarios españoles. "
        "Analiza el siguiente texto del contrato y devuelve:\n"
        "1. 🚨 Cláusulas abusivas o riesgosas (con breve explicación)\n"
        "2. ⚠️ Falta de información importante\n"
        "3. 💡 Consejos o alternativas más seguras\n\n"
        f"Texto del contrato:\n{texto}"
    )
    try:
        if es_local:
            return modelo_instancia.invoke(prompt)
        return modelo_instancia.generate_content(prompt).text
    except Exception as e:
        return f"Error al analizar cláusulas: {e}"

def comparar_pdfs_texto(texto_a, texto_b, modelo_instancia, es_local):
    sm = SequenceMatcher(None, texto_a, texto_b)
    ratio = sm.ratio()

    prompt = (
        "Compara estos dos contratos inmobiliarios y explica detalladamente las diferencias clave, "
        "nuevas cláusulas añadidas, y cambios que puedan implicar riesgo para alguna de las partes.\n\n"
        f"--- CONTRATO A ---\n{texto_a}\n\n--- CONTRATO B ---\n{texto_b}"
    )
    try:
        if es_local:
            semantic_diff = modelo_instancia.invoke(prompt)
        else:
            semantic_diff = modelo_instancia.generate_content(prompt).text
    except Exception as e:
        semantic_diff = f"Error al comparar: {e}"

    return {
        "similarity_ratio": ratio,
        "semantic_diff": semantic_diff
    }