import { apiGet, apiPost } from '../api/client';
import { useState } from 'react';

export default function SystemUser() {
  const [action, setAction] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const seedCoupons = () => {
    setLoading(true);
    setResult(null);
    apiPost('/coupons/seed')
      .then((r) => setResult(r))
      .catch((e) => setResult({ error: e.message }))
      .finally(() => setLoading(false));
  };

  return (
    <div className="page">
      <h1>System User</h1>
      <p className="page-desc">System actions and configuration</p>
      <div className="cards-grid">
        <div className="card" style={{ cursor: 'pointer' }} onClick={seedCoupons}>
          <span className="card-icon">🎫</span>
          <h3>Seed Coupons</h3>
          <p className="card-value" style={{ fontSize: '0.95rem' }}>Add default coupons</p>
        </div>
      </div>
      {loading && <p className="page-desc">Running…</p>}
      {result && (
        <div className="card" style={{ marginTop: '1.5rem', maxWidth: 400 }}>
          <pre style={{ margin: 0, fontSize: '0.9rem' }}>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
      <p className="page-placeholder" style={{ marginTop: '2rem' }}>
        Run system tasks: seed coupons, reset data, etc.
      </p>
    </div>
  );
}
