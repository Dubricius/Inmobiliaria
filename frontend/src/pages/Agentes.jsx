import { useState, useEffect, useRef } from 'react';
import axios from 'axios';

function Agentes({ usuario, chatAbierto, setChatAbierto }) {
  const [telefonoDestino, setTelefonoDestino] = useState('');
  const [error, setError] = useState('');
  
  // Estados del chat
  const [mensajes, setMensajes] = useState([]);
  const [nuevoMensaje, setNuevoMensaje] = useState('');
  const chatEndRef = useRef(null);

  // Estados de IA
  const [tabActiva, setTabActiva] = useState('formalizar');
  const [cargandoIA, setCargandoIA] = useState(false);
  const [resultadoIA, setResultadoIA] = useState('');
  const [objetivoOferta, setObjetivoOferta] = useState('');

  // 1. Conectar con propietario (si no venimos del buzón)
  const handleConectar = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await axios.get(`http://127.0.0.1:8000/api/chat-propietario/inmueble/${telefonoDestino}`);
      if (res.data.exito) {
        setChatAbierto({ mi_tel: usuario.telefono, otro_tel: telefonoDestino, inmueble: res.data.inmueble });
      } else {
        setError(res.data.mensaje);
      }
    } catch (err) {
      setError("Error de conexión con el servidor.");
    }
  };

  // 2. Cargar mensajes en tiempo real (Polling)
  useEffect(() => {
    if (!chatAbierto) return;
    
    const fetchMensajes = async () => {
      try {
        const res = await axios.get(`http://127.0.0.1:8000/api/chat-propietario/mensajes/${chatAbierto.mi_tel}/${chatAbierto.otro_tel}`);
        setMensajes(res.data);
      } catch (err) { console.error(err); }
    };

    fetchMensajes();
    const intervalo = setInterval(fetchMensajes, 2000);
    return () => clearInterval(intervalo);
  }, [chatAbierto]);

  // Auto-scroll
  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [mensajes]);

  // 3. Enviar mensaje manual
  const handleEnviarChat = async (e) => {
    e.preventDefault();
    if (!nuevoMensaje.trim()) return;
    const msgTemp = nuevoMensaje;
    setNuevoMensaje(''); // Limpiar input
    try {
      await axios.post('http://127.0.0.1:8000/api/chat-propietario/enviar', {
        mi_tel: chatAbierto.mi_tel, otro_tel: chatAbierto.otro_tel, texto: msgTemp
      });
    } catch (err) { console.error("Error al enviar", err); }
  };

  // 4. FLUJO CREWAI: Formalizar
  const handleFormalizar = async () => {
    if (!nuevoMensaje.trim()) return alert("Escribe algo en el cuadro de chat primero para formalizarlo.");
    setCargandoIA(true); setResultadoIA('');
    try {
      const res = await axios.post('http://127.0.0.1:8000/api/agentes/formalizar', {
        mensaje_informal: nuevoMensaje, inmueble: chatAbierto.inmueble
      });
      if (res.data.exito) setResultadoIA(res.data.resultado);
    } catch (err) { console.error(err); }
    setCargandoIA(false);
  };

  // 5. FLUJO CREWAI: Proponer Oferta
  const handleOferta = async () => {
    if (!objetivoOferta.trim()) return alert("Escribe cuál es tu objetivo para la oferta.");
    if (mensajes.length === 0) return alert("Debe haber historial de chat para negociar.");
    setCargandoIA(true); setResultadoIA('');
    try {
      const res = await axios.post('http://127.0.0.1:8000/api/agentes/oferta', {
        historial: mensajes, inmueble: chatAbierto.inmueble, objetivo: objetivoOferta
      });
      if (res.data.exito) setResultadoIA(res.data.resultado);
    } catch (err) { console.error(err); }
    setCargandoIA(false);
  };

  // ── VISTA 1: FORMULARIO DE CONEXIÓN ──
  if (!chatAbierto) {
    return (
      <div style={{ textAlign: 'center', padding: '4rem 2rem', maxWidth: '600px', margin: 'auto' }}>
        <h1 style={{ color: 'var(--color-primary)' }}>💬 Mensajería y Negociación</h1>
        <p style={{ color: '#666', marginBottom: '2rem' }}>Introduce el teléfono del propietario de un inmueble para iniciar un chat y desplegar los agentes de inteligencia artificial.</p>
        
        {error && <div style={{ color: 'red', padding: '1rem', background: '#fee2e2', borderRadius: '8px', marginBottom: '1rem' }}>{error}</div>}
        
        <form onSubmit={handleConectar} style={{ display: 'flex', gap: '1rem' }}>
          <input type="text" placeholder="Ej: 612345678" value={telefonoDestino} onChange={(e)=>setTelefonoDestino(e.target.value)} required style={{ flex: 1, padding: '1rem', borderRadius: '12px', border: '1px solid #ccc', fontSize: '1rem' }} />
          <button type="submit" style={{ background: 'var(--color-primary)', color: 'white', padding: '0 2rem', borderRadius: '12px', border: 'none', fontWeight: 'bold', cursor: 'pointer' }}>Conectar</button>
        </form>
      </div>
    );
  }

  // ── VISTA 2: PANEL DE CRM DOBLE ──
  return (
    <div style={{ display: 'flex', gap: '2rem', height: '100%' }}>
      
      {/* PANEL IZQUIERDO: EL CHAT */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '75vh' }}>
        
        {/* Banner del Inmueble */}
        <div style={{ background: 'linear-gradient(135deg, var(--color-primary), var(--color-secondary))', color: 'white', padding: '1rem 1.5rem', borderRadius: '12px', marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h3 style={{ margin: '0 0 0.3rem 0' }}>Chat con: {chatAbierto.otro_tel}</h3>
            <p style={{ margin: 0, fontSize: '0.9rem' }}>🏠 {chatAbierto.inmueble.tipo_inmueble} en {chatAbierto.inmueble.ubicacion} · {chatAbierto.inmueble.precio}€</p>
          </div>
          <button onClick={() => setChatAbierto(null)} style={{ background: 'rgba(255,255,255,0.2)', border: 'none', color: 'white', padding: '0.5rem 1rem', borderRadius: '8px', cursor: 'pointer' }}>Cerrar Chat</button>
        </div>

        {/* Caja de mensajes */}
        <div style={{ flex: 1, background: '#f8fafc', borderRadius: '16px', padding: '1.5rem', overflowY: 'auto', border: '1px solid #e2e8f0', display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
          {mensajes.length === 0 ? <p style={{ textAlign: 'center', color: '#94a3b8', margin: 'auto' }}>Aún no hay mensajes. ¡Di hola!</p> : null}
          {mensajes.map((m, i) => {
            const esMio = m.remitente === usuario.telefono;
            return (
              <div key={i} style={{ alignSelf: esMio ? 'flex-end' : 'flex-start', background: esMio ? 'var(--color-primary)' : 'white', color: esMio ? 'white' : 'black', padding: '0.8rem 1.2rem', borderRadius: esMio ? '16px 16px 0 16px' : '16px 16px 16px 0', maxWidth: '75%', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', border: !esMio ? '1px solid #e2e8f0' : 'none' }}>
                <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{m.texto}</p>
                <small style={{ display: 'block', textAlign: 'right', opacity: 0.7, marginTop: '0.4rem', fontSize: '0.7rem' }}>{m.hora}</small>
              </div>
            );
          })}
          <div ref={chatEndRef} />
        </div>

        {/* Input de chat manual */}
        <form onSubmit={handleEnviarChat} style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem' }}>
          <textarea value={nuevoMensaje} onChange={(e)=>setNuevoMensaje(e.target.value)} placeholder="Escribe un mensaje o usa la IA para formalizarlo..." style={{ flex: 1, padding: '1rem', borderRadius: '12px', border: '1px solid #cbd5e1', resize: 'none', height: '60px', fontFamily: 'inherit' }} />
          <button type="submit" style={{ background: 'var(--color-secondary)', color: 'white', border: 'none', borderRadius: '12px', padding: '0 1.5rem', cursor: 'pointer', fontWeight: 'bold' }}>📤</button>
        </form>
      </div>

      {/* PANEL DERECHO: HERRAMIENTAS CREWAI */}
      <div style={{ width: '400px', background: 'white', borderRadius: '16px', border: '1px solid #e2e8f0', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        
        {/* Pestañas */}
        <div style={{ display: 'flex', background: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
          <button onClick={()=>setTabActiva('formalizar')} style={getTabStyle(tabActiva === 'formalizar')}>✨ Formalizar</button>
          <button onClick={()=>setTabActiva('oferta')} style={getTabStyle(tabActiva === 'oferta')}>🤝 Ofertar</button>
          <button onClick={()=>setTabActiva('jerarquia')} style={getTabStyle(tabActiva === 'jerarquia')}>👑 Trato</button>
        </div>

        {/* Contenido de Herramientas */}
        <div style={{ padding: '1.5rem', flex: 1, overflowY: 'auto' }}>
          
          {tabActiva === 'formalizar' && (
            <div>
              <h3 style={{ color: 'var(--color-primary)', marginTop: 0 }}>Formalizar Mensaje</h3>
              <p style={{ fontSize: '0.9rem', color: '#666' }}>Escribe un borrador informal en el chat, y 3 agentes lo convertirán en un mensaje profesional.</p>
              <button onClick={handleFormalizar} disabled={cargandoIA} style={getBotiaStyle()}>{cargandoIA ? '🤖 Agentes pensando...' : '🪄 Formalizar texto del chat'}</button>
            </div>
          )}

          {tabActiva === 'oferta' && (
            <div>
              <h3 style={{ color: 'var(--color-primary)', marginTop: 0 }}>Proponer Oferta</h3>
              <p style={{ fontSize: '0.9rem', color: '#666' }}>Los agentes analizarán el historial del chat para redactar una oferta estratégica.</p>
              <input type="text" placeholder="¿Cuál es tu objetivo? Ej: Bajar 100€" value={objetivoOferta} onChange={(e)=>setObjetivoOferta(e.target.value)} style={{ width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #ccc', marginBottom: '1rem' }} />
              <button onClick={handleOferta} disabled={cargandoIA} style={getBotiaStyle()}>{cargandoIA ? '🤖 Analizando mercado...' : '🚀 Generar Oferta'}</button>
            </div>
          )}

          {tabActiva === 'jerarquia' && (
            <div>
              <h3 style={{ color: 'var(--color-primary)', marginTop: 0 }}>Cierre de Trato (Jerárquico)</h3>
              <p style={{ fontSize: '0.9rem', color: '#666' }}>Un Agente Manager supervisa a 3 agentes para detectar un acuerdo y generar un contrato PDF.</p>
              <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.85rem' }}>
                <p>👑 <b>Manager:</b> Coordina el proceso.</p>
                <p>🔍 <b>Detective:</b> Busca el acuerdo en el chat.</p>
                <p>📋 <b>Extractor:</b> Extrae las condiciones (precio, fechas).</p>
                <p>📄 <b>Redactor:</b> Genera el documento PDF.</p>
              </div>
            </div>
          )}

          {/* Caja de Resultados de la IA */}
          {resultadoIA && (
            <div style={{ marginTop: '2rem' }}>
              <h4 style={{ color: 'var(--color-accent)' }}>📋 Resultado Generado</h4>
              <div style={{ background: 'var(--color-background)', padding: '1rem', borderRadius: '8px', border: '1px solid var(--color-accent)', whiteSpace: 'pre-wrap', fontSize: '0.9rem', marginBottom: '1rem' }}>
                {resultadoIA}
              </div>
              <button onClick={() => { setNuevoMensaje(resultadoIA); setResultadoIA(''); }} style={{ width: '100%', background: 'white', border: '1px solid var(--color-primary)', color: 'var(--color-primary)', padding: '0.6rem', borderRadius: '8px', cursor: 'pointer', fontWeight: 'bold' }}>
                ⬇️ Pasar al cuadro de Chat
              </button>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}

// Estilos auxiliares
const getTabStyle = (activa) => ({
  flex: 1, padding: '1rem 0', border: 'none', background: activa ? 'white' : 'transparent', borderBottom: activa ? '3px solid var(--color-primary)' : '3px solid transparent', color: activa ? 'var(--color-primary)' : '#64748b', fontWeight: 'bold', cursor: 'pointer'
});
const getBotiaStyle = () => ({
  width: '100%', background: 'linear-gradient(135deg, var(--color-primary), var(--color-secondary))', color: 'white', border: 'none', padding: '1rem', borderRadius: '12px', fontWeight: 'bold', cursor: 'pointer', boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
});

export default Agentes;