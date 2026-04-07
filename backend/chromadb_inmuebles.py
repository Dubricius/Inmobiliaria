import chromadb
from typing import List, Dict, Any

class InmueblesRAG:
    """Clase para manejar búsquedas RAG en la base de datos de inmuebles"""
    
    def __init__(self, path="./bdd_inmobiliaria"):
        """Inicializa la conexión con ChromaDB"""
        self.cliente = chromadb.PersistentClient(path=path)
        self.coleccion = self.cliente.get_or_create_collection(
            name="inmuebles",
            metadata={"description": "Base de datos de inmuebles para asistente inmobiliario"}
        )
    
    def buscar_con_filtros(self, 
                          tipo_operacion: str,
                          tipo_vivienda: str,
                          zona: str,
                          habitaciones: int,
                          banios: int,
                          metros_min: int,
                          metros_max: int,
                          precio_min: int,
                          precio_max: int,
                          n_results: int = 10) -> List[Dict[str, Any]]:
        """
        Busca inmuebles aplicando filtros específicos
        
        Args:
            tipo_operacion: "Alquiler" o "Compra"
            tipo_vivienda: "Piso" o "Casa"
            zona: Zona específica (ej: "Madrid - Centro")
            habitaciones: Número mínimo de habitaciones
            banios: Número mínimo de baños
            metros_min: Metros cuadrados mínimos
            metros_max: Metros cuadrados máximos
            precio_min: Precio mínimo
            precio_max: Precio máximo
            n_results: Número máximo de resultados
        
        Returns:
            Lista de inmuebles que cumplen los criterios
        """
        
        # Construir query de búsqueda semántica
        query_text = f"{tipo_vivienda} en {zona} para {tipo_operacion}"
        
        # Construir filtros WHERE con operadores lógicos
        # CORRECCIÓN: Separar $gte y $lte en condiciones independientes
        where_filter = {
            "$and": [
                {"tipo_operacion": tipo_operacion},
                {"tipo_inmueble": tipo_vivienda},
                {"zona": zona},
                {"habitaciones": {"$gte": habitaciones}},
                {"banios": {"$gte": banios}},
                {"metros": {"$gte": metros_min}},
                {"metros": {"$lte": metros_max}},
                {"precio": {"$gte": precio_min}},
                {"precio": {"$lte": precio_max}}
            ]
        }
        
        try:
            # Realizar búsqueda en ChromaDB
            resultados = self.coleccion.query(
                query_texts=[query_text],
                where=where_filter,
                n_results=n_results
            )
            
            # Formatear resultados
            inmuebles_encontrados = []
            
            if resultados['ids'] and len(resultados['ids'][0]) > 0:
                for i in range(len(resultados['ids'][0])):
                    inmueble = {
                        'id': resultados['ids'][0][i],
                        'documento': resultados['documents'][0][i],
                        'metadata': resultados['metadatas'][0][i],
                        'distancia': resultados['distances'][0][i] if 'distances' in resultados else None
                    }
                    inmuebles_encontrados.append(inmueble)
            
            return inmuebles_encontrados
            
        except Exception as e:
            print(f"Error en búsqueda: {e}")
            return []
    
    def buscar_semantica(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Búsqueda semántica general sin filtros estrictos
        
        Args:
            query: Texto de búsqueda natural
            n_results: Número de resultados
        
        Returns:
            Lista de inmuebles relevantes
        """
        try:
            resultados = self.coleccion.query(
                query_texts=[query],
                n_results=n_results
            )
            
            inmuebles_encontrados = []
            
            if resultados['ids'] and len(resultados['ids'][0]) > 0:
                for i in range(len(resultados['ids'][0])):
                    inmueble = {
                        'id': resultados['ids'][0][i],
                        'documento': resultados['documents'][0][i],
                        'metadata': resultados['metadatas'][0][i],
                        'distancia': resultados['distances'][0][i] if 'distances' in resultados else None
                    }
                    inmuebles_encontrados.append(inmueble)
            
            return inmuebles_encontrados
            
        except Exception as e:
            print(f"Error en búsqueda semántica: {e}")
            return []
    
    def obtener_todos(self) -> List[Dict[str, Any]]:
        """Obtiene todos los inmuebles de la base de datos"""
        try:
            resultados = self.coleccion.get()
            
            inmuebles = []
            for i in range(len(resultados['ids'])):
                inmueble = {
                    'id': resultados['ids'][i],
                    'documento': resultados['documents'][i],
                    'metadata': resultados['metadatas'][i]
                }
                inmuebles.append(inmueble)
            
            return inmuebles
            
        except Exception as e:
            print(f"Error al obtener inmuebles: {e}")
            return []
    
    def formatear_resultado(self, inmueble: Dict[str, Any]) -> str:
        """
        Formatea un inmueble para mostrar al usuario
        
        Args:
            inmueble: Diccionario con datos del inmueble
        
        Returns:
            String formateado para mostrar
        """
        meta = inmueble['metadata']
        
        resultado = f"""
🏠 **{meta['tipo_inmueble']}** en **{meta['ubicacion']}**

📏 Superficie: {meta['metros']} m²
🛏️ Habitaciones: {meta['habitaciones']}
🚿 Baños: {meta['banios']}
💰 Precio: {meta['precio']:,} €
📞 Contacto: {meta['contacto']}

📋 {meta['tipo_operacion']}
        """
        
        return resultado.strip()
    
    def count(self) -> int:
        """Retorna el número total de inmuebles en la base de datos"""
        return self.coleccion.count()