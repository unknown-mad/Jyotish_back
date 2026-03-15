import { useState, useEffect } from 'react';
import { apiGet, apiPost } from '../api/client';

export default function Notifications() {
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState(null);
  const [tokens, setTokens] = useState([]);
  const [log, setLog] = useState([]);
  const [loadingTokens, setLoadingTokens] = useState(false);
  const [loadingLog, setLoadingLog] = useState(false);

  const loadTokens = () => {
    setLoadingTokens(true);
    apiGet('/notifications/tokens')
      .then((data) => setTokens(Array.isArray(data) ? data : []))
      .catch(() => setTokens([]))
      .finally(() => setLoadingTokens(false));
  };

  const loadLog = () => {
    setLoadingLog(true);
    apiGet('/notifications/log')
      .then((data) => setLog(Array.isArray(data) ? data : []))
      .catch(() => setLog([]))
      .finally(() => setLoadingLog(false));
  };

  useEffect(() => {
    loadTokens();
    loadLog();
  }, []);

  const handleSend = async (e) => {
    e.preventDefault();
    const t = (title || '').trim();
    if (!t) return;
    setSending(true);
    setResult(null);
    try {
      const res = await apiPost('/notifications/send', {
        title: t,
        body: (body || '').trim(),
        target: 'all',
      });
      setResult(res);
      setTitle('');
      setBody('');
      loadLog();
    } catch (err) {
      setResult({ ok: false, message: err.message || 'Failed to send' });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="page">
      <h1>Push Notifications</h1>
      <p className="page-desc">Send push notifications to app users. Devices must register FCM token via the app.</p>

      <section className="card" style={{ marginBottom: '1.5rem' }}>
        <h2 style={{ marginTop: 0, marginBottom: '1rem' }}>Send notification</h2>
        <form onSubmit={handleSend}>
          <div style={{ marginBottom: '1rem' }}>
            <label className="field-label">Title *</label>
            <input
              type="text"
              className="input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Daily Rashifal"
              required
            />
          </div>
          <div style={{ marginBottom: '1rem' }}>
            <label className="field-label">Body (optional)</label>
            <textarea
              className="input"
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Message body"
              rows={3}
              style={{ resize: 'vertical' }}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={sending}>
            {sending ? 'Sending…' : 'Send to all devices'}
          </button>
        </form>
        {result && (
          <div
            className={result.ok ? 'connection-badge' : 'connection-badge'}
            style={{
              marginTop: '1rem',
              backgroundColor: result.ok ? '#d1fae5' : '#fee2e2',
              color: result.ok ? '#065f46' : '#991b1b',
            }}
          >
            {result.ok ? (
              <>
                {result.message}
                {result.total_tokens != null && ` (${result.sent}/${result.total_tokens} devices)`}
              </>
            ) : (
              result.message
            )}
          </div>
        )}
      </section>

      <section className="card" style={{ marginBottom: '1.5rem' }}>
        <h2 style={{ marginTop: 0, marginBottom: '0.5rem' }}>Registered devices</h2>
        <p className="page-desc" style={{ marginTop: 0 }}>Devices that registered for push (app must call /notifications/register with FCM token).</p>
        {loadingTokens ? (
          <p>Loading…</p>
        ) : tokens.length === 0 ? (
          <p className="page-desc">No devices registered yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Platform</th>
                <th>User ID</th>
                <th>Mobile</th>
                <th>Registered</th>
              </tr>
            </thead>
            <tbody>
              {tokens.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>{r.platform || '—'}</td>
                  <td>{r.user_id ?? '—'}</td>
                  <td>{r.mobile ?? '—'}</td>
                  <td>{r.created_at ? new Date(r.created_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0, marginBottom: '0.5rem' }}>Sent notifications log</h2>
        {loadingLog ? (
          <p>Loading…</p>
        ) : log.length === 0 ? (
          <p className="page-desc">No notifications sent yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Body</th>
                <th>Recipients</th>
                <th>Sent at</th>
              </tr>
            </thead>
            <tbody>
              {log.map((r) => (
                <tr key={r.id}>
                  <td>{r.title}</td>
                  <td style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.body || '—'}</td>
                  <td>{r.recipient_count}</td>
                  <td>{r.created_at ? new Date(r.created_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
