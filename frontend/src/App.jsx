import { useState, useEffect } from 'react';
import axios from 'axios';
import Login from './pages/Login';
import logo from './assets/HogarFelizLogo.png';
import Asistente from './pages/Asistente';
import './App.css';
import Agentes from './pages/Agentes';
import Monetizacion from './pages/Monetizacion';
import AnalisisPDF from './pages/AnalisisPDF';
import SidebarHistorial from './pages/SidebarHistorial'; 

function App() {
  const [usuarioActivo, setUsuarioActivo] = useState(null);
  const [menuActivo, setMenuActivo] = useState('asistente');
  const [buzon, setBuzon] = useState({ tengo_inmueble: false, conversaciones: [], total_no_leidos: 0, inmueble: null });
  const [chatAbierto, setChatAbierto] = useState(null);
  const [chatActivoId, setChatActivoId] = useState(null);

  const handleLoginSuccess = (usuario) => setUsuarioActivo(usuario);
  const handleLogout = () => {
    setUsuarioActivo(null);
    setMenuActivo('asistente');
    setBuzon({ tengo_inmueble: false, conversaciones: [], total_no_leidos: 0, inmueble: null });
    setChatActivoId(null);
  };

  useEffect(() => {
    if (!usuarioActivo) return;
    const fetchBuzon = async () => {
      try {
        const response = await axios.get(`http://127.0.0.1:8000/api/buzon/${usuarioActivo.telefono}`);
        setBuzon(response.data);
      } catch (error) {
        console.error("Error obteniendo el buzón", error);
      }
    };
    fetchBuzon(); 
    const intervalo = setInterval(fetchBuzon, 3000); 
    return () => clearInterval(intervalo); 
  }, [usuarioActivo]);

  const abrirChatNegociacion = (telefonoOtro) => {
    setChatAbierto({ mi_tel: usuarioActivo.telefono, otro_tel: telefonoOtro, inmueble: buzon.inmueble });
    setMenuActivo('agentes'); 
  };

  if (!usuarioActivo) return <Login onLoginSuccess={handleLoginSuccess} />;

  const getBotonEstilo = (esActivo) => ({
    width: '100%', textAlign: 'left', padding: '1rem', marginBottom: '0.5rem',
    borderRadius: '12px', border: 'none', backgroundColor: esActivo ? 'var(--color-secondary)' : 'transparent',
    color: 'white', fontSize: '1rem', fontWeight: esActivo ? 'bold' : 'normal',
    cursor: 'pointer', transition: 'background-color 0.3s'
  });

  const renderContenido = () => {
    switch (menuActivo) {
      case 'asistente': return <Asistente usuario={usuarioActivo} chatActivoId={chatActivoId} setChatActivoId={setChatActivoId} />;
      case 'agentes': return <Agentes usuario={usuarioActivo} chatAbierto={chatAbierto} setChatAbierto={setChatAbierto} />;
      case 'pdf': return <AnalisisPDF />;
      case 'monetizacion': return <Monetizacion />;
      default: return <div>Página no encontrada</div>;
    }
  };

  return (
    <div style={{ display: 'flex', minHeight: '100vh', backgroundColor: 'var(--color-background)' }}>
      <div style={{ width: '300px', backgroundColor: 'var(--color-primary)', padding: '2rem', display: 'flex', flexDirection: 'column', boxShadow: '4px 0 15px rgba(0,0,0,0.1)', zIndex: 10, overflowY: 'auto' }}>
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <img src={logo} alt="HogarFeliz Logo" style={{ width: '120px', borderRadius: '16px', marginBottom: '1rem' }} />
          <h2 style={{ color: 'white', margin: 0, fontSize: '1.5rem' }}>Inmobiliaria Hogar Feliz</h2>
        </div>
        <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.1)', padding: '1.2rem', borderRadius: '16px', marginBottom: '2rem', color: 'white' }}>
          <h4 style={{ margin: '0 0 0.5rem 0', color: 'var(--color-accent)' }}>👤 Usuario Activo</h4>
          <p style={{ margin: '0 0 0.3rem 0', fontWeight: 'bold' }}>{usuarioActivo.nombre}</p>
          <p style={{ margin: 0, fontSize: '0.9rem', opacity: 0.8 }}>Tel: {usuarioActivo.telefono}</p>
        </div>

        {buzon.tengo_inmueble && (
          <div style={{ marginBottom: '2rem' }}>
            <h3 style={{ color: 'var(--color-accent)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              📬 Buzón
              {buzon.total_no_leidos > 0 && (
                <span style={{ background: '#ef4444', color: 'white', padding: '2px 8px', borderRadius: '12px', fontSize: '0.8rem' }}>{buzon.total_no_leidos}</span>
              )}
            </h3>
            {buzon.conversaciones.length === 0 ? (
              <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem' }}>No tienes mensajes aún.</p>
            ) : (
              buzon.conversaciones.map((conv, i) => (
                <div key={i} onClick={() => abrirChatNegociacion(conv.otro_telefono)} style={{ background: 'rgba(255,255,255,0.05)', padding: '0.8rem', borderRadius: '12px', marginBottom: '0.5rem', cursor: 'pointer', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: 'white', fontWeight: 'bold', fontSize: '0.9rem' }}>
                    📩 {conv.otro_telefono}
                    {conv.no_leidos > 0 && <span style={{ color: '#ef4444' }}>🔴 {conv.no_leidos}</span>}
                  </div>
                  <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.8rem', marginTop: '0.3rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    ↩ {conv.ultimo_mensaje}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          <button style={getBotonEstilo(menuActivo === 'asistente')} onClick={() => setMenuActivo('asistente')}>🏠 Asistente IA</button>
          <button style={getBotonEstilo(menuActivo === 'pdf')} onClick={() => setMenuActivo('pdf')}>📄 Análisis de PDF</button>
          <button style={getBotonEstilo(menuActivo === 'agentes')} onClick={() => setMenuActivo('agentes')}>🤖 Agentes CrewAI</button>
          <button style={getBotonEstilo(menuActivo === 'monetizacion')} onClick={() => setMenuActivo('monetizacion')}>💰 Monetización</button>
        </nav>

        <div style={{ marginTop: '1rem', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '1rem' }}>
          <h4 style={{ color: 'var(--color-accent)', margin: '0 0 0.5rem 0' }}>💬 Historial de Chats</h4>
          <SidebarHistorial 
            usuario={usuarioActivo} 
            chatActivoId={chatActivoId} 
            setChatActivoId={(id) => { setChatActivoId(id); setMenuActivo('asistente'); }} 
          />
        </div>

        <div style={{ marginTop: 'auto' }}>
          <button onClick={handleLogout} style={{...getBotonEstilo(false), backgroundColor: '#dc2626', textAlign: 'center', marginTop: '2rem'}}>🚪 Cerrar Sesión</button>
        </div>
      </div>

      <div style={{ flex: 1, padding: '3rem', overflowY: 'auto' }}>
        <div style={{ backgroundColor: 'white', borderRadius: '24px', padding: '3rem', minHeight: '80vh', boxShadow: '0 10px 30px rgba(0,0,0,0.05)' }}>
          {renderContenido()}
        </div>
      </div>
    </div>
  );
}

export default App;