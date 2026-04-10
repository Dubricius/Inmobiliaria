import { useState } from 'react';
import axios from 'axios';
import logo from '../assets/HogarFelizLogo.png';

function Login({ onLoginSuccess }) {
  // Estado para alternar entre Login y Registro
  const [isLoginMode, setIsLoginMode] = useState(true);
  
  // Campos del formulario
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [telefono, setTelefono] = useState('');
  const [email, setEmail] = useState('');
  
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleAuth = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      // Decidimos a qué ruta llamar según el modo en el que estemos
      const endpoint = isLoginMode 
        ? 'http://127.0.0.1:8000/api/login' 
        : 'http://127.0.0.1:8000/api/register';
        
      // Preparamos los datos a enviar
      const payload = isLoginMode 
        ? { username, password }
        : { username, password, telefono, email };

      const response = await axios.post(endpoint, payload);

      if (response.data.exito) {
        // Tanto si inicia sesión como si se registra con éxito, lo dejamos pasar a la app
        onLoginSuccess(response.data.usuario);
      } else {
        setError(response.data.mensaje);
      }
    } catch (err) {
      setError("Error de conexión con el servidor.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const toggleMode = () => {
    setIsLoginMode(!isLoginMode);
    setError('');
  };

  return (
    <div style={{
      display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', padding: '2rem'
    }}>
      <div style={{
        background: 'white', padding: '3rem', borderRadius: '24px',
        boxShadow: '0 10px 30px rgba(0,0,0,0.08)', maxWidth: '400px', width: '100%',
        borderTop: '6px solid var(--color-primary)', textAlign: 'center'
      }}>
        
        <img src={logo} alt="HogarFeliz Logo" style={{ width: '150px', marginBottom: '1rem' }} />
        
        <h2 style={{ color: 'var(--color-primary)', margin: '0 0 0.5rem 0' }}>
          {isLoginMode ? 'Bienvenido de nuevo' : 'Crea tu cuenta'}
        </h2>
        <p style={{ color: '#666', marginBottom: '2rem' }}>
          {isLoginMode ? 'Inicia sesión para continuar' : 'Únete a Inmobiliaria Hogar Feliz'}
        </p>

        {error && (
          <div style={{ background: '#fee2e2', color: '#dc2626', padding: '0.8rem', borderRadius: '8px', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleAuth} style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
          
          <div style={{ textAlign: 'left' }}>
            <label style={labelStyle}>Nombre de Usuario</label>
            <input 
              type="text" 
              value={username} 
              onChange={(e) => setUsername(e.target.value)} 
              placeholder="Ej: carlos_m"
              required
              style={inputStyle}
            />
          </div>

          {/* Estos campos solo aparecen si estamos en modo Registro */}
          {!isLoginMode && (
            <>
              <div style={{ textAlign: 'left' }}>
                <label style={labelStyle}>Teléfono</label>
                <input 
                  type="text" 
                  value={telefono} 
                  onChange={(e) => setTelefono(e.target.value)} 
                  placeholder="Ej: 612345678"
                  required={!isLoginMode}
                  style={inputStyle}
                />
              </div>

              <div style={{ textAlign: 'left' }}>
                <label style={labelStyle}>Correo Electrónico</label>
                <input 
                  type="email" 
                  value={email} 
                  onChange={(e) => setEmail(e.target.value)} 
                  placeholder="ejemplo@correo.com"
                  required={!isLoginMode}
                  style={inputStyle}
                />
              </div>
            </>
          )}

          <div style={{ textAlign: 'left' }}>
            <label style={labelStyle}>Contraseña</label>
            <input 
              type="password" 
              value={password} 
              onChange={(e) => setPassword(e.target.value)} 
              placeholder="••••••••"
              required
              style={inputStyle}
            />
          </div>

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              background: 'var(--color-primary)', color: 'white', padding: '1rem', 
              borderRadius: '8px', border: 'none', fontSize: '1rem', fontWeight: 'bold', 
              cursor: loading ? 'not-allowed' : 'pointer', marginTop: '0.5rem',
              transition: 'background 0.3s'
            }}>
            {loading ? 'Conectando...' : (isLoginMode ? 'Iniciar Sesión' : 'Registrarse')}
          </button>
        </form>

        {/* Botón para alternar entre Login y Registro */}
        <div style={{ marginTop: '1.5rem', fontSize: '0.9rem', color: '#64748b' }}>
          {isLoginMode ? '¿No tienes cuenta? ' : '¿Ya tienes una cuenta? '}
          <button 
            onClick={toggleMode}
            style={{
              background: 'none', border: 'none', color: 'var(--color-secondary)', 
              fontWeight: 'bold', cursor: 'pointer', padding: 0, fontSize: '0.9rem', textDecoration: 'underline'
            }}>
            {isLoginMode ? 'Regístrate aquí' : 'Inicia sesión'}
          </button>
        </div>

      </div>
    </div>
  );
}

// Estilos extraídos para limpiar el HTML
const labelStyle = { display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: 'var(--color-primary)', fontSize: '0.9rem' };
const inputStyle = { width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '1rem', boxSizing: 'border-box' };

export default Login;