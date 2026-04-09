import { useState, useRef, useEffect } from 'react';
import axios from 'axios';

function Asistente({ usuario, chatActivoId, setChatActivoId }) {
  const [mensaje, setMensaje] = useState('');
  const [historial, setHistorial] = useState([]);
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  // ── ESTADO DE UBICACIONES DINÁMICAS ──
  const [datosUbicacion, setDatosUbicacion] = useState({});

  // Filtros
  const [operacion, setOperacion] = useState('Alquiler');
  const [tipo, setTipo] = useState('Piso');
  const [ciudad, setCiudad] = useState('');
  const [zona, setZona] = useState('');
  const [habitaciones, setHabitaciones] = useState(2);
  const [banos, setBanos] = useState(1);
  
  // Sliders visuales
  const [metrosMin, setMetrosMin] = useState(40);
  const [precioMax, setPrecioMax] = useState(1250);
  const [modeloIA, setModeloIA] = useState('Modelo rápido'); 

  // 🔄 1. Cargar las ubicaciones dinámicamente desde el backend
  useEffect(() => {
    const fetchUbicaciones = async () => {
      try {
        const res = await axios.get('http://127.0.0.1:8000/api/ubicaciones');
        if (res.data.exito && Object.keys(res.data.datos).length > 0) {
          const ubicaciones = res.data.datos;
          setDatosUbicacion(ubicaciones);
          
          // Seleccionar la primera ciudad y zona por defecto
          const primeraCiudad = Object.keys(ubicaciones)[0];
          setCiudad(primeraCiudad);
          setZona(ubicaciones[primeraCiudad][0]);
        }
      } catch (error) {
        console.error("Error cargando ubicaciones", error);
      }
    };
    fetchUbicaciones();
  }, []);

  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [historial]);
  
  // 🔄 2. Actualizar zona cuando cambia la ciudad
  useEffect(() => { 
    if (ciudad && datosUbicacion[ciudad]) {
      setZona(datosUbicacion[ciudad][0]); 
    }
  }, [ciudad, datosUbicacion]);

  useEffect(() => {
    if (operacion === 'Alquiler') { setPrecioMax(1250); } 
    else { setPrecioMax(350000); }
  }, [operacion]);

  useEffect(() => {
    const cargarHistorialSeleccionado = async () => {
      if (!chatActivoId) {
        setHistorial([]);
        return;
      }
      try {
        const res = await axios.get(`http://127.0.0.1:8000/api/historial/${usuario.telefono}`);
        if (res.data[chatActivoId]) {
          setHistorial(res.data[chatActivoId].mensajes || []);
        }
      } catch (error) {
        console.error("Error al cargar historial", error);
      }
    };
    cargarHistorialSeleccionado();
  }, [chatActivoId, usuario.telefono]);

  const handleEnviar = async (e) => {
    e.preventDefault();
    if (!mensaje.trim()) return;

    const nuevoHistorial = [...historial, { role: 'user', content: mensaje }];
    setHistorial(nuevoHistorial);
    setMensaje('');
    setLoading(true);

    try {
      const response = await axios.post('http://127.0.0.1:8000/api/chat', {
        telefono: usuario.telefono,
        chat_id: chatActivoId, 
        mensaje: mensaje,
        historial: historial,
        modelo: modeloIA,
        email: usuario.email || 'usuario@correo.com'
      });
      
      setHistorial([...nuevoHistorial, { role: 'ai', content: response.data.respuesta }]);
      
      if (!chatActivoId && response.data.chat_id && setChatActivoId) {
        setChatActivoId(response.data.chat_id);
      }
    } catch (error) {
      console.error(error);
      setHistorial([...nuevoHistorial, { role: 'ai', content: "❌ Error de conexión con Python." }]);
    } finally {
      setLoading(false);
    }
  };

  const handleBuscar = async () => {
    setLoading(true);
    const mensajeBusqueda = `Buscando ${tipo}s en ${zona} para ${operacion} (Max: ${precioMax}€)...`;
    const nuevoHistorial = [...historial, { role: 'user', content: mensajeBusqueda }];
    setHistorial(nuevoHistorial);

    try {
      const response = await axios.post('http://127.0.0.1:8000/api/buscar', {
        telefono: usuario.telefono,
        chat_id: chatActivoId,
        operacion, tipo, zona, habitaciones, banos,
        metrosMin: Number(metrosMin), 
        metrosMax: 10000, 
        precioMin: 0,     
        precioMax: Number(precioMax),
        modelo: modeloIA
      });

      setHistorial([...nuevoHistorial, { role: 'ai', content: response.data.respuesta }]);
      
      if (!chatActivoId && response.data.chat_id && setChatActivoId) {
        setChatActivoId(response.data.chat_id);
      }
    } catch (error) {
      console.error(error);
      setHistorial([...nuevoHistorial, { role: 'ai', content: "❌ Error al buscar inmuebles." }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', gap: '2rem', height: '100%' }}>
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '70vh' }}>
        <h2 style={{ color: 'var(--color-primary)', marginTop: 0 }}>💭 Conversación</h2>
        <div style={{ flex: 1, backgroundColor: '#f8fafc', borderRadius: '16px', padding: '1.5rem', overflowY: 'auto', border: '1px solid #e2e8f0', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {historial.length === 0 ? (
            <div style={{ textAlign: 'center', margin: 'auto', color: '#94a3b8' }}>
              <h3 style={{ color: 'var(--color-secondary)' }}>👋 ¡Bienvenido!</h3>
              <p>Soy el Capitán Inmobiliario. Usa los filtros o escríbeme un mensaje.</p>
            </div>
          ) : (
            historial.map((msg, index) => (
              <div key={index} style={{
                alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                backgroundColor: msg.role === 'user' ? 'var(--color-primary)' : 'white',
                color: msg.role === 'user' ? 'white' : 'var(--color-text-main)',
                padding: '1rem',
                borderRadius: msg.role === 'user' ? '16px 16px 0 16px' : '16px 16px 16px 0',
                maxWidth: '75%',
                boxShadow: '0 2px 5px rgba(0,0,0,0.05)',
                border: msg.role === 'ai' ? '1px solid #e2e8f0' : 'none',
                whiteSpace: 'pre-wrap'
              }}>
                <strong style={{ display: 'block', marginBottom: '0.3rem', fontSize: '0.85rem', color: msg.role === 'user' ? '#e2e8f0' : 'var(--color-secondary)' }}>
                  {msg.role === 'user' ? '👤 Tú' : '🤖 Capitán Inmobiliario'}
                </strong>
                {msg.content}
              </div>
            ))
          )}
          {loading && <div style={{ color: '#94a3b8', fontStyle: 'italic' }}>El Capitán está pensando...</div>}
          <div ref={chatEndRef} />
        </div>
        <form onSubmit={handleEnviar} style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
          <input type="text" value={mensaje} onChange={(e) => setMensaje(e.target.value)} placeholder="Escribe aquí tu pregunta..." style={{ flex: 1, padding: '1rem', borderRadius: '12px', border: '1px solid #cbd5e1', fontSize: '1rem' }} />
          <button type="submit" disabled={loading} style={{ backgroundColor: 'var(--color-primary)', color: 'white', border: 'none', borderRadius: '12px', padding: '0 1.5rem', cursor: loading ? 'not-allowed' : 'pointer', fontWeight: 'bold', fontSize: '1.2rem' }}>📤</button>
        </form>
      </div>

      <div style={{ width: '320px', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <h3 style={{ color: 'var(--color-primary)', marginTop: 0 }}>🔍 Filtros de Búsqueda</h3>
        <select value={operacion} onChange={e => setOperacion(e.target.value)} style={inputStyle}><option value="Alquiler">🏢 Alquiler</option><option value="Compra">🏢 Compra</option></select>
        <select value={tipo} onChange={e => setTipo(e.target.value)} style={inputStyle}><option value="Piso">🏘️ Piso</option><option value="Casa">🏘️ Casa</option></select>
        
        {/* 👇 AQUÍ USAMOS LOS DATOS DINÁMICOS */}
        {Object.keys(datosUbicacion).length > 0 ? (
          <>
            <select value={ciudad} onChange={e => setCiudad(e.target.value)} style={inputStyle}>
              {Object.keys(datosUbicacion).map(c => <option key={c} value={c}>🌆 {c}</option>)}
            </select>
            <select value={zona} onChange={e => setZona(e.target.value)} style={inputStyle}>
              {datosUbicacion[ciudad]?.map(z => <option key={z} value={z}>📍 {z}</option>)}
            </select>
          </>
        ) : (
          <p style={{ fontSize: '0.85rem', color: '#94a3b8' }}>Cargando zonas...</p>
        )}

        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <div style={{ flex: 1 }}><label style={labelStyle}>🛏️ Hab.</label><select value={habitaciones} onChange={e => setHabitaciones(Number(e.target.value))} style={inputStyle}>{[1,2,3,4,5].map(n => <option key={n} value={n}>{n}</option>)}</select></div>
          <div style={{ flex: 1 }}><label style={labelStyle}>🚿 Baños</label><select value={banos} onChange={e => setBanos(Number(e.target.value))} style={inputStyle}>{[1,2,3].map(n => <option key={n} value={n}>{n}</option>)}</select></div>
        </div>
        <div><label style={labelStyle}>📏 Metros m² (Mín: {metrosMin})</label><input type="range" min="40" max="250" value={metrosMin} onChange={e => setMetrosMin(e.target.value)} style={{ width: '100%' }} /></div>
        <div><label style={labelStyle}>💰 Precio € (Máx: {precioMax})</label><input type="range" min={operacion === 'Alquiler' ? 500 : 40000} max={operacion === 'Alquiler' ? 2000 : 700000} value={precioMax} onChange={e => setPrecioMax(e.target.value)} style={{ width: '100%' }} /></div>
        <button onClick={handleBuscar} disabled={loading} style={{ backgroundColor: 'var(--color-secondary)', color: 'white', border: 'none', padding: '1rem', borderRadius: '12px', fontWeight: 'bold', cursor: 'pointer', marginTop: '1rem' }}>🔎 Buscar Inmuebles</button>

        <hr style={{ borderColor: '#e2e8f0', width: '100%', margin: '1rem 0' }} />
        <h4 style={{ color: 'var(--color-primary)', margin: 0 }}>⚙️ Configuración IA</h4>
        <select value={modeloIA} onChange={e => setModeloIA(e.target.value)} style={inputStyle}>
          <option value="Modelo rápido">Modelo rápido (Gemini Flash)</option>
          <option value="Modelo extenso">Modelo extenso (Gemma 3 27B)</option>
          <option value="Modelo por defecto">Modelo por defecto (Local)</option>
          <option value="✨ Asistente Experto (Gemini FC)">✨ Experto (Gemini FC)</option>
        </select>
      </div>
    </div>
  );
}

const inputStyle = { width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #cbd5e1', backgroundColor: 'white' };
const labelStyle = { display: 'block', fontSize: '0.85rem', fontWeight: 'bold', color: 'var(--color-primary)', marginBottom: '0.3rem' };

export default Asistente;