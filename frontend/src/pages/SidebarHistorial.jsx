import { useState, useEffect } from 'react';
import axios from 'axios';

export default function SidebarHistorial({ usuario, chatActivoId, setChatActivoId }) {
  const [historial, setHistorial] = useState({});
  const [cargando, setCargando] = useState(true);

  const cargarHistorial = async () => {
    try {
      const res = await axios.get(`http://127.0.0.1:8000/api/historial/${usuario.telefono}`);
      setHistorial(res.data);
    } catch (error) {
      console.error("Error cargando historial", error);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    if (usuario?.telefono) cargarHistorial();
  }, [usuario, chatActivoId]);

  // ✨ LA MAGIA OCURRE AQUÍ: Llamamos a Python para que él cree el chat
  const handleNuevoChat = async () => {
    try {
      const res = await axios.post(`http://127.0.0.1:8000/api/historial/${usuario.telefono}/nuevo`);
      if (res.data.exito) {
        const { chat_id, chat_data } = res.data;
        
        // Lo añadimos a la lista visual de React y lo marcamos como activo
        setHistorial(prev => ({ ...prev, [chat_id]: chat_data }));
        setChatActivoId(chat_id);
      }
    } catch (error) {
      console.error("Error creando chat", error);
    }
  };

  const handleBorrarChat = async (chatId, e) => {
    e.stopPropagation();
    if (!window.confirm('¿Seguro que quieres borrar este chat?')) return;

    try {
      await axios.delete(`http://127.0.0.1:8000/api/historial/${usuario.telefono}/${chatId}`);
      const nuevoHistorial = { ...historial };
      delete nuevoHistorial[chatId];
      setHistorial(nuevoHistorial);
      
      if (chatActivoId === chatId) setChatActivoId(null);
    } catch (error) {
      console.error("Error borrando chat", error);
    }
  };

  if (cargando) return <div style={{ padding: '1rem', color: 'white', opacity: 0.7, fontSize: '0.9rem' }}>Cargando chats...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '1rem' }}>
      <button 
        onClick={handleNuevoChat} 
        style={{ width: '100%', background: 'rgba(255,255,255,0.1)', color: 'white', border: '1px dashed rgba(255,255,255,0.3)', padding: '0.8rem', borderRadius: '12px', cursor: 'pointer', fontWeight: 'bold', transition: '0.2s' }}
        onMouseOver={(e) => e.target.style.background = 'rgba(255,255,255,0.2)'}
        onMouseOut={(e) => e.target.style.background = 'rgba(255,255,255,0.1)'}
      >
        ➕ Nuevo Chat
      </button>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem', maxHeight: '250px', overflowY: 'auto', paddingRight: '5px' }}>
        {Object.keys(historial).length === 0 ? (
          <p style={{ fontSize: '0.85rem', color: 'rgba(255,255,255,0.6)', textAlign: 'center', marginTop: '1rem' }}>No hay chats recientes.</p>
        ) : (
          Object.entries(historial).reverse().map(([chatId, datos]) => (
            <div 
              key={chatId}
              onClick={() => setChatActivoId(chatId)}
              style={{ 
                padding: '0.6rem 0.8rem', 
                borderRadius: '8px', 
                cursor: 'pointer',
                background: chatActivoId === chatId ? 'rgba(255,255,255,0.2)' : 'transparent',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                color: 'white',
                border: '1px solid transparent',
                borderColor: chatActivoId === chatId ? 'rgba(255,255,255,0.3)' : 'transparent'
              }}
            >
              <div style={{ overflow: 'hidden', flex: 1 }}>
                <div style={{ fontWeight: 'bold', fontSize: '0.85rem', whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>
                  {datos.titulo}
                </div>
                <div style={{ fontSize: '0.7rem', opacity: 0.7 }}>{datos.fecha}</div>
              </div>
              
              <button 
                onClick={(e) => handleBorrarChat(chatId, e)}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', opacity: 0.5, fontSize: '0.9rem' }}
                title="Borrar chat"
                onMouseOver={(e) => e.target.style.opacity = 1}
                onMouseOut={(e) => e.target.style.opacity = 0.5}
              >
                🗑️
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}