import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './Layout.css';

const navItems = [
  { path: '/', label: 'Dashboard', icon: '📊' },
  { path: '/notifications', label: 'Notifications', icon: '🔔' },
  { path: '/panchang', label: 'Panchang', icon: '📅' },
  { path: '/rashifal', label: 'Rashifal', icon: '🌟' },
  { path: '/users', label: 'Users', icon: '👤' },
  { path: '/kundali', label: 'Kundali', icon: '🔮' },
  { path: '/matching', label: 'Matching', icon: '💕' },
  { path: '/payment', label: 'Payment', icon: '💳' },
  { path: '/wallet', label: 'Wallet', icon: '💰' },
  { path: '/ai-configuration', label: 'AI Configuration', icon: '🤖' },
  { path: '/system-user', label: 'System User', icon: '⚙️' },
];

export default function Layout() {
  const { user, logout, isLoggedIn } = useAuth();
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h2 className="logo">Jyotish Admin</h2>
          {isLoggedIn && user && (
            <p className="sidebar-user">{user.name || user.email || user.mobile || 'User'}</p>
          )}
        </div>
        <nav className="sidebar-nav">
          {navItems.map(({ path, label, icon }) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
              end={path === '/'}
            >
              <span className="nav-icon">{icon}</span>
              <span className="nav-label">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          {isLoggedIn ? (
            <button className="btn-logout" onClick={logout}>Logout</button>
          ) : (
            <NavLink to="/login" className="nav-item" style={{ justifyContent: 'center', margin: 0 }}>Login</NavLink>
          )}
        </div>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
