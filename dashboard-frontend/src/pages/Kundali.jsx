import { useState } from 'react';
import { apiPost } from '../api/client';

export default function Kundali() {
  const [form, setForm] = useState({
    name: '',
    date_of_birth: '1990-01-15',
    time_of_birth: '10:30:00',
    place_of_birth: 'Mumbai, India',
    user_id: '',
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setLoading(true);
    const payload = {
      ...form,
      user_id: form.user_id ? Number(form.user_id) : undefined,
    };
    if (!payload.user_id) delete payload.user_id;
    try {
      const res = await apiPost('/kundali/', payload);
      setResult(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>Kundali</h1>
      <p className="page-desc">Generate birth chart (uses Vedika when VEDIKA_API_KEY is set)</p>
      {error && <div className="login-error" style={{ marginBottom: '1rem' }}>{error}</div>}
      <form onSubmit={handleSubmit} className="form-card" style={{ maxWidth: 450 }}>
        <h3>Birth Details</h3>
        <input
          placeholder="Name"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          required
        />
        <input
          type="date"
          placeholder="Date of Birth"
          value={form.date_of_birth}
          onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
          required
        />
        <input
          placeholder="Time (HH:MM:SS)"
          value={form.time_of_birth}
          onChange={(e) => setForm({ ...form, time_of_birth: e.target.value })}
          required
        />
        <input
          placeholder="Place of birth"
          value={form.place_of_birth}
          onChange={(e) => setForm({ ...form, place_of_birth: e.target.value })}
          required
        />
        <input
          type="number"
          placeholder="User ID (optional)"
          value={form.user_id}
          onChange={(e) => setForm({ ...form, user_id: e.target.value })}
        />
        <button type="submit" disabled={loading}>{loading ? 'Generating…' : 'Generate Chart'}</button>
      </form>
      {result && (
        <div className="card" style={{ marginTop: '1.5rem' }}>
          <h3>Chart: {result.user}</h3>
          <pre style={{ margin: 0, fontSize: '0.8rem', maxHeight: 400, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
            {JSON.stringify(result.kundali, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
