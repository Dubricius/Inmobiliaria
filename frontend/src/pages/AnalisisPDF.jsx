import { useState } from 'react';
import axios from 'axios';

function AnalisisPDF() {
  const [archivos, setArchivos] = useState([]);
  const [textos, setTextos] = useState([]);
  const [modeloIA, setModeloIA] = useState('Modelo rápido');
  const [cargando, setCargando] = useState(false);
  const [resultado, setResultado] = useState('');
  const [pregunta, setPregunta] = useState('');

  // Manejar subida de archivos
  const handleUpload = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;
    if (files.length > 2) return alert("Máximo 2 documentos permitidos.");
    
    setArchivos(files);
    setCargando(true);
    setResultado('');

    const formData = new FormData();
    files.forEach(file => formData.append("archivos", file));

    try {
      const res = await axios.post('http://127.0.0.1:8000/api/pdf/extraer', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setTextos(res.data.textos);
    } catch (error) {
      console.error(error);
      alert("Error al extraer texto del PDF.");
    }
    setCargando(false);
  };

  // Acciones de IA
  const ejecutarAccion = async (endpoint, payload) => {
    setCargando(true);
    setResultado('');
    try {
      const res = await axios.post(`http://127.0.0.1:8000/api/pdf/${endpoint}`, payload);
      setResultado(res.data.resultado);
    } catch (error) {
      console.error(error);
      setResultado("❌ Error al procesar la solicitud con la IA.");
    }
    setCargando(false);
  };

  return (
    <div style={{ display: 'flex', gap: '2rem', height: '100%' }}>
      
      {/* ── PANEL IZQUIERDO: ARCHIVOS ── */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <h2 style={{ color: 'var(--color-primary)', marginTop: 0 }}>📄 Análisis de Contratos</h2>
        <p style={{ color: '#64748b' }}>Sube 1 o 2 contratos en formato PDF para analizarlos o compararlos.</p>

        <div style={{ background: 'white', padding: '2rem', borderRadius: '16px', border: '2px dashed #cbd5e1', textAlign: 'center', marginBottom: '1.5rem' }}>
          <input type="file" accept=".pdf" multiple onChange={handleUpload} style={{ cursor: 'pointer' }} />
        </div>

        <div style={{ display: 'flex', gap: '1rem', overflowY: 'auto' }}>
          {textos.map((texto, i) => (
            <div key={i} style={{ flex: 1, background: '#f8fafc', padding: '1rem', borderRadius: '12px', border: '1px solid #e2e8f0' }}>
              <h4 style={{ margin: '0 0 0.5rem 0', color: 'var(--color-secondary)' }}>📄 Documento {i + 1}</h4>
              <div style={{ fontSize: '0.8rem', color: '#475569', height: '250px', overflowY: 'auto', whiteSpace: 'pre-wrap' }}>
                {texto.substring(0, 1500)}...
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ── PANEL DERECHO: HERRAMIENTAS IA ── */}
      <div style={{ width: '400px', background: 'white', borderRadius: '16px', border: '1px solid #e2e8f0', padding: '1.5rem', display: 'flex', flexDirection: 'column' }}>
        <h3 style={{ color: 'var(--color-primary)', marginTop: 0 }}>🤖 Herramientas IA</h3>
        
        <select value={modeloIA} onChange={e => setModeloIA(e.target.value)} style={{ width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #cbd5e1', marginBottom: '1.5rem' }}>
          <option value="Modelo rápido">Modelo rápido (Gemini Flash)</option>
          <option value="Modelo extenso">Modelo extenso (Gemini Pro)</option>
          <option value="Modelo por defecto">Modelo por defecto (Local)</option>
        </select>

        {textos.length === 0 && <p style={{ color: '#94a3b8', textAlign: 'center' }}>Sube un PDF para habilitar las herramientas.</p>}

        {textos.length === 1 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <button onClick={() => ejecutarAccion('resumir', { texto: textos[0], modelo: modeloIA })} style={btnStyle} disabled={cargando}>📝 Resumir PDF</button>
            <button onClick={() => ejecutarAccion('analizar', { texto: textos[0], modelo: modeloIA })} style={{...btnStyle, background: '#ef4444'}} disabled={cargando}>⚠️ Detectar Cláusulas Peligrosas</button>
            
            <hr style={{ borderColor: '#e2e8f0', margin: '1rem 0' }} />
            
            <input type="text" placeholder="Haz una pregunta sobre el PDF..." value={pregunta} onChange={e => setPregunta(e.target.value)} style={{ padding: '0.8rem', borderRadius: '8px', border: '1px solid #ccc' }} />
            <button onClick={() => ejecutarAccion('preguntar', { texto: textos[0], pregunta, modelo: modeloIA })} style={{...btnStyle, background: 'var(--color-secondary)'}} disabled={cargando || !pregunta}>❓ Preguntar</button>
          </div>
        )}

        {textos.length === 2 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <button onClick={() => ejecutarAccion('comparar', { texto_a: textos[0], texto_b: textos[1], modelo: modeloIA })} style={btnStyle} disabled={cargando}>⚖️ Comparar Contratos</button>
          </div>
        )}

        <div style={{ marginTop: '2rem', flex: 1, overflowY: 'auto' }}>
          {cargando && <p style={{ color: '#64748b', fontStyle: 'italic', textAlign: 'center' }}>⚙️ Procesando con IA...</p>}
          {resultado && (
             <div style={{ background: 'var(--color-background)', padding: '1.5rem', borderRadius: '12px', border: '1px solid var(--color-accent)', whiteSpace: 'pre-wrap', fontSize: '0.9rem' }}>
               {typeof resultado === 'string' ? resultado : (
                 <>
                   <h4 style={{ color: 'var(--color-primary)' }}>Similitud: {(resultado.similarity_ratio * 100).toFixed(2)}%</h4>
                   <p>{resultado.semantic_diff}</p>
                 </>
               )}
             </div>
          )}
        </div>

      </div>
    </div>
  );
}

const btnStyle = { width: '100%', padding: '1rem', borderRadius: '12px', border: 'none', background: 'var(--color-primary)', color: 'white', fontWeight: 'bold', cursor: 'pointer' };

export default AnalisisPDF;