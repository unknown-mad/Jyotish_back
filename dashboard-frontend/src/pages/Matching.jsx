import { useState } from 'react';
import { apiPost } from '../api/client';

const defaultPerson = { date_of_birth: '1990-01-15', time_of_birth: '10:30:00', place_of_birth: 'Mumbai, India' };

export default function Matching() {
  const [person1, setPerson1] = useState({ ...defaultPerson });
  const [person2, setPerson2] = useState({ ...defaultPerson });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const updatePerson = (n, field, value) => {
    if (n === 1) setPerson1((p) => ({ ...p, [field]: value }));
    else setPerson2((p) => ({ ...p, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setLoading(true);
    try {
      const res = await apiPost('/matching/', { person1, person2 });
      setResult(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>Matching</h1>
      <p className="page-desc">Kundali compatibility (Ashtakoota via Vedika)</p>
      {error && <div className="login-error" style={{ marginBottom: '1rem' }}>{error}</div>}
      <form onSubmit={handleSubmit} className="form-card" style={{ maxWidth: 500 }}>
        <h3>Person 1</h3>
        <input
          type="date"
          value={person1.date_of_birth}
          onChange={(e) => updatePerson(1, 'date_of_birth', e.target.value)}
          required
        />
        <input
          placeholder="Time (HH:MM:SS)"
          value={person1.time_of_birth}
          onChange={(e) => updatePerson(1, 'time_of_birth', e.target.value)}
          required
        />
        <input
          placeholder="Place of birth"
          value={person1.place_of_birth}
          onChange={(e) => updatePerson(1, 'place_of_birth', e.target.value)}
          required
        />
        <h3 style={{ marginTop: '1rem' }}>Person 2</h3>
        <input
          type="date"
          value={person2.date_of_birth}
          onChange={(e) => updatePerson(2, 'date_of_birth', e.target.value)}
          required
        />
        <input
          placeholder="Time (HH:MM:SS)"
          value={person2.time_of_birth}
          onChange={(e) => updatePerson(2, 'time_of_birth', e.target.value)}
          required
        />
        <input
          placeholder="Place of birth"
          value={person2.place_of_birth}
          onChange={(e) => updatePerson(2, 'place_of_birth', e.target.value)}
          required
        />
        <button type="submit" disabled={loading} style={{ marginTop: '1rem' }}>
          {loading ? 'Matching…' : 'Get Compatibility'}
        </button>
      </form>
      {result && (
        <div className="card" style={{ marginTop: '1.5rem' }}>
          <h3>Compatibility Result</h3>
          <pre style={{ margin: 0, fontSize: '0.85rem', maxHeight: 500, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
