import { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { apiGet, apiPost, getApiUrl } from '../api/client';
import { useAuth } from '../context/AuthContext';

const getDateRange = () => {
  const d = new Date();
  const start = d.toISOString().slice(0, 10);
  const endD = new Date(d);
  endD.setDate(endD.getDate() + 30);
  const end = endD.toISOString().slice(0, 10);
  return { start, end };
};

export default function Dashboard() {
  const [connected, setConnected] = useState(null);
  const [muhurtaData, setMuhurtaData] = useState(null);
  const [muhurtaLoading, setMuhurtaLoading] = useState(false);
  const [muhurtaError, setMuhurtaError] = useState('');
  const [showAuspicious, setShowAuspicious] = useState(false);
  const [todayRashifal, setTodayRashifal] = useState([]);
  const [rashifalLoading, setRashifalLoading] = useState(false);
  const { user, isLoggedIn } = useAuth();

  useEffect(() => {
    apiGet('/health')
      .then((data) => setConnected(data.status === 'ok'))
      .catch(() => setConnected(false));
  }, []);

  useEffect(() => {
    setRashifalLoading(true);
    apiGet('/rashifal/today')
      .then((data) => setTodayRashifal(Array.isArray(data) ? data : []))
      .catch(() => setTodayRashifal([]))
      .finally(() => setRashifalLoading(false));
  }, []);

  const fetchAuspiciousTime = async (forceRefresh = false) => {
    setShowAuspicious(true);
    if (muhurtaData && !forceRefresh) return;
    setMuhurtaLoading(true);
    setMuhurtaError('');
    if (forceRefresh) setMuhurtaData(null);
    const { start, end } = getDateRange();
    try {
      const res = await apiPost('/vedika/muhurta', {
        activity: 'marriage',
        start_date: start,
        end_date: end,
        place_of_birth: 'Delhi',
        max_results: 10,
      });
      const data = res?.data ?? res;
      setMuhurtaData(Array.isArray(data) ? { muhurtas: data } : data);
    } catch (e) {
      const msg = e.message || 'Failed to fetch auspicious times';
      setMuhurtaError(msg.includes('VEDIKA_API_KEY') ? 'Set VEDIKA_API_KEY in backend .env' : msg);
      setMuhurtaData(null);
    } finally {
      setMuhurtaLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>Dashboard</h1>
      <p className="page-desc">Overview of your Jyotish platform</p>
      <div className="connection-badge">
        <span className={`status-dot ${connected === true ? 'ok' : connected === false ? 'err' : 'pending'}`} />
        API: {getApiUrl()}
        {connected === true && ' — Connected'}
        {connected === false && ' — Start backend: uvicorn app.main:app'}
      </div>
      <div className="cards-grid">
        <div
          className="card"
          style={{ cursor: 'pointer' }}
          onClick={fetchAuspiciousTime}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && fetchAuspiciousTime()}
        >
          <span className="card-icon">🕐</span>
          <h3>Auspicious Time</h3>
          <p className="card-value">Muhurta</p>
          <p style={{ fontSize: '0.8rem', color: '#94a3b8', margin: '0.25rem 0 0' }}>Click to view</p>
        </div>
        <div className="card">
          <span className="card-icon">👤</span>
          <h3>Current User</h3>
          <p className="card-value">{isLoggedIn && user ? (user.name || user.email || user.mobile || 'Logged in') : '—'}
            {!isLoggedIn && <NavLink to="/login" className="link"> Login</NavLink>}
          </p>
        </div>
        <div className="card">
          <span className="card-icon">💳</span>
          <h3>Payments</h3>
          <p className="card-value"><NavLink to="/payment" className="link">Initiate</NavLink></p>
        </div>
        <div className="card">
          <span className="card-icon">💰</span>
          <h3>Wallet</h3>
          <p className="card-value"><NavLink to="/wallet" className="link">Manage</NavLink></p>
        </div>
      </div>

      {/* Today's Rashifal */}
      <div className="card" style={{ marginTop: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
          <h3 style={{ margin: 0 }}>Today&apos;s Rashifal</h3>
          <NavLink to="/rashifal" className="btn-sm" style={{ textDecoration: 'none' }}>View all</NavLink>
        </div>
        {rashifalLoading && <p className="page-desc">Loading…</p>}
        {!rashifalLoading && todayRashifal.length > 0 && (
          <div className="rashifal-strip-grid">
            {todayRashifal.slice(0, 6).map((r) => (
              <div key={r.zodiac_sign} className="rashifal-strip-item">
                <span className="sign-name">{r.zodiac_sign}</span>
                <p className="sign-prediction">
                  {r.prediction ? (r.prediction.slice(0, 120) + (r.prediction.length > 120 ? '…' : '')) : '—'}
                </p>
              </div>
            ))}
          </div>
        )}
        {!rashifalLoading && todayRashifal.length === 0 && (
          <p className="page-desc" style={{ marginTop: '0.5rem' }}>No rashifal for today. <NavLink to="/rashifal" className="link">Open Rashifal</NavLink> to refresh.</p>
        )}
      </div>

      {showAuspicious && (
        <div className="card" style={{ marginTop: '1.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
            <h3 style={{ margin: 0 }}>Auspicious Times (Muhurta)</h3>
            <button type="button" className="btn-sm" onClick={() => fetchAuspiciousTime(true)} disabled={muhurtaLoading}>
              {muhurtaLoading ? 'Loading…' : 'Refresh'}
            </button>
          </div>
          {muhurtaLoading && <p className="page-desc">Loading…</p>}
          {muhurtaError && (
            <div className="login-error" style={{ marginTop: '1rem', marginBottom: '0.5rem' }}>
              {muhurtaError}
              <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>Add VEDIKA_API_KEY in .env and restart backend.</p>
            </div>
          )}
          {muhurtaData && !muhurtaError && (
            <>
              {((Array.isArray(muhurtaData) && muhurtaData.length > 0) || (muhurtaData.muhurtas?.length > 0)) ? (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Rank</th>
                        <th>Date</th>
                        <th>Time</th>
                        <th>Score</th>
                        <th>Recommendation</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(muhurtaData.muhurtas || muhurtaData).map((m, i) => (
                        <tr key={i}>
                          <td>{m.rank}</td>
                          <td>{m.date}</td>
                          <td>{m.startTime} – {m.endTime}</td>
                          <td>{m.score}</td>
                          <td style={{ maxWidth: 300 }}>{m.recommendation || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="page-desc">No muhurtas found. Check VEDIKA_API_KEY or try another date range.</p>
              )}
              {muhurtaData?.inauspiciousPeriods?.length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                  <h4 style={{ fontSize: '0.95rem', color: '#94a3b8' }}>Inauspicious Periods</h4>
                  <ul style={{ paddingLeft: '1.5rem', margin: '0.5rem 0 0' }}>
                    {muhurtaData.inauspiciousPeriods.map((p, i) => (
                      <li key={i} style={{ marginBottom: '0.25rem' }}>
                        {p.date}: {p.reason}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <details style={{ marginTop: '1rem' }}>
                <summary>All Data (JSON)</summary>
                <pre style={{ margin: '0.5rem 0 0', fontSize: '0.8rem', overflow: 'auto', maxHeight: 400 }}>
                  {JSON.stringify(muhurtaData, null, 2)}
                </pre>
              </details>
            </>
          )}
        </div>
      )}
    </div>
  );
}
