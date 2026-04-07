import React from 'react';
import imagenInmobiliaria from '../assets/inmobiliaria.jpg';

function Monetizacion() {
  return (
    <div style={{ padding: '1rem', maxWidth: '1000px', margin: '0 auto' }}>
      
      {/* ── CABECERA ── */}
      <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
        <h1 style={{ color: 'var(--color-primary)', fontSize: '2.5rem', marginBottom: '0.5rem' }}>
          💰 Modelo de Monetización
        </h1>
        <h3 style={{ color: '#64748b', fontWeight: 'normal', marginTop: 0 }}>
          Estrategias para rentabilizar tu asistente inmobiliario
        </h3>
      </div>

      {/* ── TARJETAS DE MODELOS ── */}
      <div style={{ display: 'flex', gap: '2rem', marginBottom: '4rem', flexWrap: 'wrap' }}>
        
        {/* Tarjeta B2B */}
        <div style={{ 
          flex: '1 1 300px', 
          background: 'white', 
          borderRadius: '20px', 
          padding: '2.5rem', 
          borderTop: '6px solid var(--color-primary)',
          boxShadow: '0 10px 30px rgba(0,0,0,0.08)'
        }}>
          <h2 style={{ color: 'var(--color-primary)', marginTop: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            💼 Modelo B2B
          </h2>
          <h4 style={{ color: '#64748b', textTransform: 'uppercase', letterSpacing: '1px', fontSize: '0.85rem' }}>
            Integración Empresarial
          </h4>
          <p style={{ color: '#475569', lineHeight: 1.8, marginBottom: '2rem' }}>
            Modelo de rentabilización B2B en el que se acordará un <strong>pago recurrente</strong> con otras empresas para integrar nuestro ChatBot en su página web.
          </p>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0, color: '#475569', lineHeight: 2 }}>
            <li>✅ Contratos mensuales/anuales</li>
            <li>✅ Personalización por empresa</li>
            <li>✅ Soporte técnico premium</li>
            <li>✅ Análisis y reportes exclusivos</li>
          </ul>
        </div>

        {/* Tarjeta Freemium */}
        <div style={{ 
          flex: '1 1 300px', 
          background: 'linear-gradient(135deg, var(--color-primary) 0%, var(--color-secondary) 100%)', 
          borderRadius: '20px', 
          padding: '2.5rem', 
          color: 'white',
          boxShadow: '0 10px 30px rgba(84, 107, 65, 0.2)'
        }}>
          <h2 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'white' }}>
            🎯 Modelo Freemium
          </h2>
          <h4 style={{ color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '1px', fontSize: '0.85rem' }}>
            Acceso Escalonado
          </h4>
          <p style={{ lineHeight: 1.8, marginBottom: '2rem', color: 'rgba(255,255,255,0.9)' }}>
            Modelo Freemium con el cual limitamos el tiempo de uso del Bot o simplemente restringimos algunas funcionalidades a todo aquel usuario que no pague la <strong>cuota mensual de 4,99€</strong>.
          </p>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0, lineHeight: 2, color: 'white' }}>
            <li>🆓 Versión básica gratuita</li>
            <li>⭐ Premium: búsquedas ilimitadas</li>
            <li>⭐ Análisis avanzado de PDFs</li>
            <li>⭐ Alertas personalizadas</li>
          </ul>
        </div>

      </div>

      {/* ── IMAGEN PROMOCIONAL ── */}
      <div style={{ textAlign: 'center', marginBottom: '4rem' }}>
        <img 
          src={imagenInmobiliaria} 
          alt="Transforma tu negocio inmobiliario con IA" 
          style={{ width: '100%', maxWidth: '800px', borderRadius: '16px', boxShadow: '0 8px 25px rgba(0,0,0,0.1)' }} 
        />
        <p style={{ color: '#64748b', fontStyle: 'italic', marginTop: '1rem' }}>
          Transforma tu negocio inmobiliario con IA
        </p>
      </div>

      {/* ── TABLA COMPARATIVA ── */}
      <div>
        <h3 style={{ color: 'var(--color-primary)', textAlign: 'center', marginBottom: '2rem', fontSize: '1.8rem' }}>
          📊 Comparativa de Planes
        </h3>
        
        <div style={{ overflowX: 'auto', borderRadius: '16px', boxShadow: '0 4px 15px rgba(0,0,0,0.05)', border: '1px solid #e2e8f0' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', background: 'white', textAlign: 'center' }}>
            <thead>
              <tr style={{ background: 'var(--color-primary)', color: 'white' }}>
                <th style={{ padding: '1.2rem', textAlign: 'left' }}>Característica</th>
                <th style={{ padding: '1.2rem' }}>Gratis</th>
                <th style={{ padding: '1.2rem' }}>Premium (4,99€/mes)</th>
                <th style={{ padding: '1.2rem' }}>Empresarial (Personalizado)</th>
              </tr>
            </thead>
            <tbody style={{ color: '#334155' }}>
              <tr style={{ borderBottom: '1px solid #e2e8f0' }}>
                <td style={{ padding: '1rem', textAlign: 'left', fontWeight: 'bold' }}>Búsquedas diarias</td>
                <td>5</td>
                <td style={{ color: 'var(--color-primary)', fontWeight: 'bold' }}>Ilimitadas</td>
                <td style={{ color: 'var(--color-primary)', fontWeight: 'bold' }}>Ilimitadas</td>
              </tr>
              <tr style={{ borderBottom: '1px solid #e2e8f0', background: '#f8fafc' }}>
                <td style={{ padding: '1rem', textAlign: 'left', fontWeight: 'bold' }}>Análisis PDF</td>
                <td>❌</td>
                <td>✅</td>
                <td>✅</td>
              </tr>
              <tr style={{ borderBottom: '1px solid #e2e8f0' }}>
                <td style={{ padding: '1rem', textAlign: 'left', fontWeight: 'bold' }}>Historial de chats</td>
                <td>7 días</td>
                <td>Ilimitado</td>
                <td>Ilimitado</td>
              </tr>
              <tr style={{ borderBottom: '1px solid #e2e8f0', background: '#f8fafc' }}>
                <td style={{ padding: '1rem', textAlign: 'left', fontWeight: 'bold' }}>Soporte</td>
                <td>Email</td>
                <td>Chat prioritario</td>
                <td>Dedicado 24/7</td>
              </tr>
              <tr>
                <td style={{ padding: '1rem', textAlign: 'left', fontWeight: 'bold' }}>Integración web</td>
                <td>❌</td>
                <td>❌</td>
                <td>✅</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}

export default Monetizacion;