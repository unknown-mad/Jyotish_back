import { useState, useEffect } from 'react';
import { apiPost } from '../api/client';

const todayStr = () => {
  const d = new Date();
  return d.toISOString().slice(0, 10);
};

const PLACES = ['Delhi', 'Mumbai', 'Chennai', 'Bangalore', 'Kolkata', 'Hyderabad', 'Pune', 'Ahmedabad'];

export default function Panchang() {
  const [date, setDate] = useState(todayStr());
  const [place, setPlace] = useState('Delhi');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchPanchang = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await apiPost('/vedika/panchang', {
        date,
        place_of_birth: place,
      });
      setData(res?.data ?? res);
    } catch (e) {
      setError(e.message || 'Failed to fetch panchang');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPanchang();
  }, [date, place]);

  const handleFetch = (e) => {
    e?.preventDefault();
    fetchPanchang();
  };

  const renderValue = (v) => {
    if (v == null) return '—';
    if (typeof v === 'object') return JSON.stringify(v);
    return String(v);
  };

  const flatten = (obj, prefix = '') => {
    if (obj == null || typeof obj !== 'object') return [[prefix, obj]];
    const rows = [];
    for (const [k, v] of Object.entries(obj)) {
      const key = prefix ? `${prefix}.${k}` : k;
      if (v != null && typeof v === 'object' && !Array.isArray(v) && !(v instanceof Date)) {
        rows.push(...flatten(v, key));
      } else {
        rows.push([key, v]);
      }
    }
    return rows;
  };

  return (
    <div className="page">
      <h1>Panchang</h1>
      <p className="page-desc">Daily panchang — tithi, nakshatra, yoga, karana</p>

      <form onSubmit={handleFetch} className="form-card" style={{ maxWidth: 450, marginBottom: '1.5rem' }}>
        <h3>Today&apos;s Panchang</h3>
        <label>Date</label>
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
        <label>Place</label>
        <select value={place} onChange={(e) => setPlace(e.target.value)}>
          {PLACES.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <button type="submit" disabled={loading}>
          {loading ? 'Loading…' : 'Get Panchang'}
        </button>
        {error && <div className="login-error" style={{ marginTop: '0.5rem' }}>{error}</div>}
      </form>

      {data && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Panchang — {date} ({place})</h3>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Field</th>
                  <th>Value</th>
                </tr>
              </thead>
              <tbody>
                {flatten(data).map(([k, v], i) => (
                  <tr key={i}>
                    <td style={{ textTransform: 'capitalize' }}>{k.replace(/_/g, ' ')}</td>
                    <td>{renderValue(v)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details style={{ marginTop: '1rem' }}>
            <summary>Raw JSON</summary>
            <pre style={{ margin: '0.5rem 0 0', fontSize: '0.8rem', overflow: 'auto', maxHeight: 300 }}>
              {JSON.stringify(data, null, 2)}
            </pre>
          </details>
        </div>
      )}
    </div>
  );
}
