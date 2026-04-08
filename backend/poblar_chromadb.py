import chromadb
from chromadbx import RandomSHA256Generator
import random

# Configurar cliente ChromaDB (usa persistente local)
cliente_chroma = chromadb.PersistentClient(path="./bdd_inmobiliaria")

# Crear o obtener la colección de inmuebles
coleccion_inmuebles = cliente_chroma.get_or_create_collection(
    name="inmuebles",
    metadata={"description": "Base de datos de inmuebles para asistente inmobiliario"}
)

# Datos de los inmuebles del PDF + contactos generados
inmuebles = [
    {
        "id": "001",
        "tipo_inmueble": "Piso",
        "tipo_operacion": "Compra",
        "metros": 97,
        "precio": 405355,
        "ubicacion": "Madrid - Centro",
        "ciudad": "Madrid",
        "zona": "Madrid - Centro",
        "habitaciones": 5,
        "banios": 2,
        "contacto": "612345001",
        "descripcion": "Este piso situado en Madrid - Centro ofrece 97 m² bien distribuidos, con 5 habitaciones y 2 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "002",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Compra",
        "metros": 174,
        "precio": 361327,
        "ubicacion": "Valencia - Playa",
        "ciudad": "Valencia",
        "zona": "Valencia - Playa",
        "habitaciones": 4,
        "banios": 1,
        "contacto": "623456002",
        "descripcion": "Esta casa situada en Valencia - Playa ofrece 174 m² bien distribuidos, con 4 habitaciones y 1 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "003",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Compra",
        "metros": 194,
        "precio": 130476,
        "ubicacion": "Sevilla - Triana",
        "ciudad": "Sevilla",
        "zona": "Sevilla - Triana",
        "habitaciones": 4,
        "banios": 2,
        "contacto": "634567003",
        "descripcion": "Esta casa situada en Sevilla - Triana ofrece 194 m² bien distribuidos, con 4 habitaciones y 2 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "004",
        "tipo_inmueble": "Piso",
        "tipo_operacion": "Compra",
        "metros": 63,
        "precio": 273507,
        "ubicacion": "Barcelona - Gracia",
        "ciudad": "Barcelona",
        "zona": "Barcelona - Gracia",
        "habitaciones": 5,
        "banios": 1,
        "contacto": "645678004",
        "descripcion": "Este piso situado en Barcelona - Gracia ofrece 63 m² bien distribuidos, con 5 habitaciones y 1 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "005",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Compra",
        "metros": 152,
        "precio": 210719,
        "ubicacion": "Bilbao - Deusto",
        "ciudad": "Bilbao",
        "zona": "Bilbao - Deusto",
        "habitaciones": 2,
        "banios": 1,
        "contacto": "656789005",
        "descripcion": "Esta casa situada en Bilbao - Deusto ofrece 152 m² bien distribuidos, con 2 habitaciones y 1 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "006",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Alquiler",
        "metros": 145,
        "precio": 1020,
        "ubicacion": "Madrid - Chamartin",
        "ciudad": "Madrid",
        "zona": "Madrid - Chamartin",
        "habitaciones": 1,
        "banios": 2,
        "contacto": "667890006",
        "descripcion": "Esta casa situada en Madrid - Chamartin ofrece 145 m² bien distribuidos, con 1 habitaciones y 2 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "007",
        "tipo_inmueble": "Piso",
        "tipo_operacion": "Alquiler",
        "metros": 40,
        "precio": 857,
        "ubicacion": "Barcelona - Sants",
        "ciudad": "Barcelona",
        "zona": "Barcelona - Sants",
        "habitaciones": 3,
        "banios": 1,
        "contacto": "678901007",
        "descripcion": "Este piso situado en Barcelona - Sants ofrece 40 m² bien distribuidos, con 3 habitaciones y 1 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "008",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Alquiler",
        "metros": 132,
        "precio": 1654,
        "ubicacion": "Valencia - Campanar",
        "ciudad": "Valencia",
        "zona": "Valencia - Campanar",
        "habitaciones": 2,
        "banios": 1,
        "contacto": "689012008",
        "descripcion": "Esta casa situada en Valencia - Campanar ofrece 132 m² bien distribuidos, con 2 habitaciones y 1 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    },
    {
        "id": "009",
        "tipo_inmueble": "Casa",
        "tipo_operacion": "Alquiler",
        "metros": 149,
        "precio": 835,
        "ubicacion": "Melilla - Paseo",
        "ciudad": "Melilla",
        "zona": "Melilla - Paseo",
        "habitaciones": 3,
        "banios": 2,
        "contacto": "690123009",
        "descripcion": "Esta casa situada en Melilla - Paseo ofrece 149 m² bien distribuidos, con 3 habitaciones y 2 baños. Es una opción ideal para quienes buscan comodidad y buena ubicación."
    }
]

# Preparar datos para ChromaDB
ids = []
documentos = []
metadatas = []

for inmueble in inmuebles:
    ids.append(inmueble["id"])
    
    # Documento: descripción completa para búsqueda semántica
    doc = f"""
    {inmueble['tipo_inmueble']} en {inmueble['ubicacion']} para {inmueble['tipo_operacion']}.
    {inmueble['metros']} metros cuadrados, {inmueble['habitaciones']} habitaciones, {inmueble['banios']} baños.
    Precio: {inmueble['precio']} euros.
    {inmueble['descripcion']}
    Contacto: {inmueble['contacto']}
    """
    documentos.append(doc.strip())
    
    # Metadatos: todos los campos estructurados para filtrado
    metadatas.append({
        "tipo_inmueble": inmueble["tipo_inmueble"],
        "tipo_operacion": inmueble["tipo_operacion"],
        "metros": inmueble["metros"],
        "precio": inmueble["precio"],
        "ubicacion": inmueble["ubicacion"],
        "ciudad": inmueble["ciudad"],
        "zona": inmueble["zona"],
        "habitaciones": inmueble["habitaciones"],
        "banios": inmueble["banios"],
        "contacto": inmueble["contacto"]
    })

# Limpiar colección si existe (para re-ejecutar el script)
try:
    coleccion_inmuebles.delete(ids=ids)
except:
    pass

# Añadir todos los inmuebles a ChromaDB
coleccion_inmuebles.add(
    ids=ids,
    documents=documentos,
    metadatas=metadatas
)

print(f"✅ Base de datos poblada con {len(inmuebles)} inmuebles")
print(f"📊 Total de documentos en la colección: {coleccion_inmuebles.count()}")

# Verificar con una consulta de ejemplo
resultado_prueba = coleccion_inmuebles.query(
    query_texts=["Busco un piso en Madrid"],
    n_results=2
)

print("\n🔍 Prueba de búsqueda: 'Busco un piso en Madrid'")
for i, doc in enumerate(resultado_prueba['documents'][0]):
    print(f"\n--- Resultado {i+1} ---")
    print(doc)