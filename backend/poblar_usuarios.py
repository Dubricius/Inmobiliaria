from chromadb_usuarios import UsuariosRAG

# Inicializar RAG de usuarios
usuarios_rag = UsuariosRAG()

# Usuarios iniciales adaptados con email, contraseña y nombre_usuario (nombre)
usuarios_iniciales = [
    {"nombre": "carlos_m", "telefono": "612345001", "email": "carlos@mail.com", "password": "123"},
    {"nombre": "ana_lopez", "telefono": "623456002", "email": "ana@mail.com", "password": "123"},
    {"nombre": "miguel_s", "telefono": "634567003", "email": "miguel@mail.com", "password": "123"},
    {"nombre": "laura_g", "telefono": "645678004", "email": "laura@mail.com", "password": "123"},
    {"nombre": "david_f", "telefono": "656789005", "email": "david@mail.com", "password": "123"},
    {"nombre": "sara_r", "telefono": "667890006", "email": "sara@mail.com", "password": "123"},
    {"nombre": "pablo_j", "telefono": "678901007", "email": "pablo@mail.com", "password": "123"},
    {"nombre": "elena_m", "telefono": "689012008", "email": "elena@mail.com", "password": "123"},
    {"nombre": "javier_r", "telefono": "690123009", "email": "javier@mail.com", "password": "123"},
]

print("🚀 Poblando base de datos de usuarios...")
print("=" * 50)

# Registrar cada usuario
usuarios_registrados = 0
for usuario in usuarios_iniciales:
    resultado = usuarios_rag.registrar_usuario(
        username=usuario["nombre"],
        telefono=usuario["telefono"],
        email=usuario["email"],
        password=usuario["password"]
    )
    
    if resultado['exito']:
        print(f"✅ Registrado: {usuario['nombre']} - {usuario['telefono']}")
        usuarios_registrados += 1
    else:
        print(f"⚠️  Ya existe o error: {usuario['nombre']} - {resultado['mensaje']}")

print("=" * 50)
print(f"✅ Proceso completado: {usuarios_registrados} usuarios registrados")
print(f"📊 Total de usuarios en la base de datos: {usuarios_rag.count()}")

# Verificar con una búsqueda de prueba
print("\n🔍 Prueba de autenticación con 'carlos_m' y contraseña '123'")
resultado_auth = usuarios_rag.autenticar("carlos_m", "123")
if resultado_auth['exito']:
    print(f"✅ Autenticación exitosa: {resultado_auth['usuario']}")
else:
    print(f"❌ Error: {resultado_auth['mensaje']}")