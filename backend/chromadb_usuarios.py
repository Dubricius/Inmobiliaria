import chromadb
from typing import List, Dict, Any, Optional
import hashlib

class UsuariosRAG:
    """Clase para manejar usuarios en la base de datos"""
    
    def __init__(self, path="./bdd_inmobiliaria"):
        """Inicializa la conexión con ChromaDB"""
        self.cliente = chromadb.PersistentClient(path=path)
        self.coleccion = self.cliente.get_or_create_collection(
            name="usuarios",
            metadata={"description": "Base de datos de usuarios del sistema"}
        )
    
    def _generar_id(self, username: str) -> str:
        """Genera un ID único basado en el nombre de usuario"""
        return hashlib.md5(username.encode()).hexdigest()
        
    def _hash_password(self, password: str) -> str:
        """Cifra la contraseña usando SHA-256 para no guardarla en texto plano"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def registrar_usuario(self, username: str, telefono: str, email: str, password: str) -> Dict[str, Any]:
        """
        Registra un nuevo usuario en el sistema con todos los campos requeridos.
        """
        try:
            # Verificar si el usuario ya existe
            if self.buscar_por_username(username):
                return {
                    'exito': False,
                    'mensaje': 'Este nombre de usuario ya está en uso',
                    'usuario': None
                }
                
            # Verificar si el teléfono ya existe
            if self.buscar_por_telefono(telefono):
                return {
                    'exito': False,
                    'mensaje': 'Este número de teléfono ya está registrado',
                    'usuario': None
                }
            
            user_id = self._generar_id(username)
            password_hash = self._hash_password(password)
            
            # Documento para búsqueda semántica
            documento = f"Usuario {username} con teléfono {telefono} y email {email}"
            
            # Metadatos estructurados
            metadata = {
                "nombre": username, # Mantenemos la key 'nombre' para compatibilidad con main.py
                "telefono": telefono,
                "email": email,
                "password": password_hash
            }
            
            # Añadir a ChromaDB
            self.coleccion.add(
                ids=[user_id],
                documents=[documento],
                metadatas=[metadata]
            )
            
            return {
                'exito': True,
                'mensaje': 'Usuario registrado exitosamente',
                'usuario': {
                    'id': user_id,
                    'nombre': username,
                    'telefono': telefono,
                    'email': email
                }
            }
            
        except Exception as e:
            print(f"Error al registrar usuario: {e}")
            return {
                'exito': False,
                'mensaje': f'Error al registrar: {str(e)}',
                'usuario': None
            }

    def buscar_por_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Busca un usuario por su nombre de usuario"""
        try:
            resultados = self.coleccion.get(
                where={"nombre": username}
            )
            
            if resultados['ids'] and len(resultados['ids']) > 0:
                return {
                    'id': resultados['ids'][0],
                    'nombre': resultados['metadatas'][0]['nombre'],
                    'telefono': resultados['metadatas'][0]['telefono'],
                    'email': resultados['metadatas'][0].get('email', ''),
                    'password': resultados['metadatas'][0].get('password', '')
                }
            return None
        except Exception as e:
            print(f"Error al buscar usuario: {e}")
            return None
    
    def buscar_por_telefono(self, telefono: str) -> Optional[Dict[str, Any]]:
        """
        Busca un usuario por su número de teléfono. 
        Mantenemos esta función intacta porque se usa en los agentes (crewai_agentes.py).
        """
        try:
            resultados = self.coleccion.get(
                where={"telefono": telefono}
            )
            
            if resultados['ids'] and len(resultados['ids']) > 0:
                return {
                    'id': resultados['ids'][0],
                    'nombre': resultados['metadatas'][0]['nombre'],
                    'telefono': resultados['metadatas'][0]['telefono']
                }
            
            return None
            
        except Exception as e:
            print(f"Error al buscar usuario por teléfono: {e}")
            return None
    
    def autenticar(self, username: str, password: str) -> Dict[str, Any]:
        """
        Autentica verificando nombre de usuario y contraseña cifrada.
        """
        try:
            usuario = self.buscar_por_username(username)
            
            if not usuario:
                return {
                    'exito': False,
                    'mensaje': 'Nombre de usuario incorrecto o no existe',
                    'usuario': None
                }
            
            # Verificar que la contraseña coincida con el hash guardado
            if usuario['password'] == self._hash_password(password):
                # Quitamos la contraseña del diccionario antes de devolverlo por seguridad
                usuario_seguro = {k: v for k, v in usuario.items() if k != 'password'}
                return {
                    'exito': True,
                    'mensaje': 'Autenticación exitosa',
                    'usuario': usuario_seguro
                }
            else:
                return {
                    'exito': False,
                    'mensaje': 'Contraseña incorrecta',
                    'usuario': None
                }
                
        except Exception as e:
            print(f"Error en autenticación: {e}")
            return {
                'exito': False,
                'mensaje': f'Error: {str(e)}',
                'usuario': None
            }
    
    def obtener_todos_usuarios(self) -> List[Dict[str, Any]]:
        """Obtiene todos los usuarios registrados"""
        try:
            resultados = self.coleccion.get()
            
            usuarios = []
            for i in range(len(resultados['ids'])):
                usuario = {
                    'id': resultados['ids'][i],
                    'nombre': resultados['metadatas'][i]['nombre'],
                    'telefono': resultados['metadatas'][i]['telefono'],
                    'email': resultados['metadatas'][i].get('email', '')
                }
                usuarios.append(usuario)
            
            return usuarios
            
        except Exception as e:
            print(f"Error al obtener usuarios: {e}")
            return []
    
    def count(self) -> int:
        """Retorna el número total de usuarios"""
        return self.coleccion.count()