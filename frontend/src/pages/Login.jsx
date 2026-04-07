import { useState } from 'react';
import axios from 'axios';
import logo from '../assets/HogarFelizLogo.png';

function Login({ onLoginSuccess }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await axios.post('http://127.0.0.1:8000/api/login', {
        username: username,
        password: password
      });

      if (response.data.exito) {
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
        
        <h2 style={{ color: 'var(--color-primary)', margin: '0 0 0.5rem 0' }}>Bienvenido</h2>
        <p style={{ color: '#666', marginBottom: '2rem' }}>Inicia sesión para continuar</p>

        {error && (
          <div style={{ background: '#fee2e2', color: '#dc2626', padding: '0.8rem', borderRadius: '8px', marginBottom: '1.5rem' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
          <div style={{ textAlign: 'left' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: 'var(--color-primary)' }}>Nombre de Usuario</label>
            <input 
              type="text" 
              value={username} 
              onChange={(e) => setUsername(e.target.value)} 
              placeholder="Ej: carlos_m"
              required
              style={{ width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #ccc', fontSize: '1rem' }}
            />
          </div>

          <div style={{ textAlign: 'left' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: 'var(--color-primary)' }}>Contraseña</label>
            <input 
              type="password" 
              value={password} 
              onChange={(e) => setPassword(e.target.value)} 
              placeholder="••••••••"
              required
              style={{ width: '100%', padding: '0.8rem', borderRadius: '8px', border: '1px solid #ccc', fontSize: '1rem' }}
            />
          </div>

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              background: 'var(--color-primary)', color: 'white', padding: '1rem', 
              borderRadius: '8px', border: 'none', fontSize: '1rem', fontWeight: 'bold', 
              cursor: loading ? 'not-allowed' : 'pointer', marginTop: '1rem',
              transition: 'background 0.3s'
            }}>
            {loading ? 'Conectando...' : 'Iniciar Sesión'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default Login;