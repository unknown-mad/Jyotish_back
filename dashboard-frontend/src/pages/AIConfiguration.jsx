import { useState, useEffect, useRef } from 'react';
import { apiGet, apiPost, apiPatch } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function AIConfiguration() {
  const { user, refreshUser } = useAuth();
  const [vedikaHealth, setVedikaHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    question: '',
    date_of_birth: '',
    time_of_birth: '00:00:00',
    place_of_birth: '',
  });
  const [result, setResult] = useState(null);
  const [queryLoading, setQueryLoading] = useState(false);
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileSaved, setProfileSaved] = useState(false);
  const [error, setError] = useState('');
  const [chatMessages, setChatMessages] = useState([]);
  const [userInput, setUserInput] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [showQueryForm, setShowQueryForm] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    apiGet('/vedika/health')
      .then(setVedikaHealth)
      .catch(() => setVedikaHealth(null))
      .finally(() => setLoading(false));
  }, []);

  // Fetch DOB, time, location from profile when user is logged in
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  useEffect(() => {
    if (user?.date_of_birth || user?.birth_time || user?.birth_place) {
      setForm((f) => ({
        ...f,
        date_of_birth: user.date_of_birth || f.date_of_birth,
        time_of_birth: user.birth_time || f.time_of_birth || '00:00:00',
        place_of_birth: user.birth_place || f.place_of_birth,
      }));
    }
  }, [user]);

  const saveToProfile = async () => {
    if (!user || !form.date_of_birth || !form.place_of_birth) return;
    setProfileSaving(true);
    setError('');
    try {
      await apiPatch('/auth/me', {
        date_of_birth: form.date_of_birth,
        birth_time: form.time_of_birth || '00:00:00',
        birth_place: form.place_of_birth,
      });
      setProfileSaved(true);
      refreshUser();
    } catch (e) {
      setError(e.message);
    } finally {
      setProfileSaving(false);
    }
  };

  const handleChatSend = async () => {
    const msg = (userInput || '').trim();
    if (!msg) return;
    setChatMessages((prev) => [...prev, { role: 'user', text: msg }]);
    setUserInput('');

    if (!confirmed) {
      const lastBot = [...chatMessages].reverse().find((m) => m.role === 'bot');
      const isConfirm = ['yes', 'confirm', 'correct', 'ok', 'okay', 'ya', 'yeah', 'sure'].some(
        (w) => msg.toLowerCase().includes(w)
      );
      if (lastBot?.text?.includes('Please confirm') && isConfirm) {
        setConfirmed(true);
        setChatMessages((prev) => [
          ...prev,
          { role: 'bot', text: 'Great! What would you like to know? Type your astrology question below.' },
        ]);
        setShowQueryForm(true);
      } else if (!chatMessages.some((m) => m.role === 'bot')) {
        const userName = user?.name || user?.mobile || user?.email || 'User';
        const place = form.place_of_birth || 'Not set';
        const dob = form.date_of_birth || 'Not set';
        const time = form.time_of_birth || '00:00:00';
        const botMsg = `Hi ${userName}, thanks for coming! Your birth place: ${place}, your DOB: ${dob}, your birth time: ${time}. Please confirm if this is correct.`;
        setChatMessages((prev) => [...prev, { role: 'bot', text: botMsg }]);
      }
    } else {
      if (!form.date_of_birth || !form.place_of_birth) {
        setChatMessages((prev) => [
          ...prev,
          {
            role: 'bot',
            text: 'Please fill in your birth details (DOB, place) in the form below first, then ask your question.',
          },
        ]);
        setShowQueryForm(true);
        return;
      }
      setForm((f) => ({ ...f, question: msg }));
      setShowQueryForm(true);
      setQueryLoading(true);
      setError('');
      setResult(null);
      try {
        const res = await apiPost('/vedika/astrology/query-by-place', {
          question: msg,
          date_of_birth: form.date_of_birth,
          time_of_birth: form.time_of_birth || '00:00:00',
          place_of_birth: form.place_of_birth,
        });
        setResult(res);
        const answerText =
          typeof res === 'string'
            ? res
            : res?.answer || res?.response || res?.data?.answer || JSON.stringify(res);
        setChatMessages((prev) => [
          ...prev,
          { role: 'bot', text: answerText },
        ]);
      } catch (e) {
        setError(e.message);
        setChatMessages((prev) => [
          ...prev,
          { role: 'bot', text: `Sorry, there was an error: ${e.message}` },
        ]);
      } finally {
        setQueryLoading(false);
      }
    }
  };

  const handleChatKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleChatSend();
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setQueryLoading(true);
    try {
      const res = await apiPost('/vedika/astrology/query-by-place', {
        question: form.question,
        date_of_birth: form.date_of_birth,
        time_of_birth: form.time_of_birth || '00:00:00',
        place_of_birth: form.place_of_birth,
      });
      setResult(res);
    } catch (e) {
      setError(e.message || 'Request failed');
    } finally {
      setQueryLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>AI Configuration</h1>
      <p className="page-desc">Vedika API status and AI astrology query</p>

      <div className="cards-grid">
        <div className="card">
          <span className="card-icon">🤖</span>
          <h3>Vedika API</h3>
          {loading ? (
            <p className="card-value">Checking…</p>
          ) : vedikaHealth?.status === 'ok' ? (
            <p className="card-value">Connected</p>
          ) : (
            <p className="card-value" style={{ color: '#ef4444' }}>Not configured</p>
          )}
        </div>
      </div>

      {/* Chat-style flow */}
      <div className="card" style={{ marginTop: '1.5rem', maxWidth: 600 }}>
        <h3>Chat</h3>
        <p style={{ fontSize: '0.85rem', color: '#94a3b8', marginBottom: '1rem' }}>
          Type any message to start. Bot will greet you and show your birth details for confirmation.
        </p>
        <div
          style={{
            minHeight: 200,
            maxHeight: 350,
            overflowY: 'auto',
            border: '1px solid rgba(255,255,255,0.1)',
            borderRadius: 8,
            padding: '1rem',
            marginBottom: '1rem',
            background: 'rgba(0,0,0,0.2)',
          }}
        >
          {chatMessages.map((m, i) => (
            <div
              key={i}
              style={{
                textAlign: m.role === 'user' ? 'right' : 'left',
                marginBottom: '0.75rem',
              }}
            >
              <span
                style={{
                  display: 'inline-block',
                  padding: '0.5rem 0.75rem',
                  borderRadius: 8,
                  background: m.role === 'user' ? 'rgba(233,69,96,0.2)' : 'rgba(255,255,255,0.08)',
                  maxWidth: '85%',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                }}
              >
                {m.text}
              </span>
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <input
            placeholder={confirmed ? 'Type your question...' : 'Type here...'}
            value={userInput}
            onChange={(e) => setUserInput(e.target.value)}
            onKeyDown={handleChatKey}
            style={{ flex: 1 }}
          />
          <button type="button" onClick={handleChatSend} disabled={queryLoading}>
            Send
          </button>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="form-card" style={{ marginTop: '1.5rem', maxWidth: 500 }}>
        <h3>AI Astrology Query</h3>
        <p style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
          {user ? 'Birth details pre-filled from your profile. Update user profile to change.' : 'Login to auto-fill DOB, time, and place from profile.'}
        </p>
        <label>Question</label>
        <input
          placeholder="Ask an astrology question..."
          value={form.question}
          onChange={(e) => setForm({ ...form, question: e.target.value })}
          required
        />
        <label>Date of birth (YYYY-MM-DD or DD-MM-YYYY)</label>
        <input
          placeholder="e.g. 1990-01-15"
          value={form.date_of_birth}
          onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
          required
        />
        <label>Time of birth</label>
        <input
          placeholder="HH:MM:SS"
          value={form.time_of_birth}
          onChange={(e) => setForm({ ...form, time_of_birth: e.target.value })}
        />
        <label>Place of birth</label>
        <input
          placeholder="e.g. Mumbai, Delhi"
          value={form.place_of_birth}
          onChange={(e) => setForm({ ...form, place_of_birth: e.target.value })}
          required
        />
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          <button type="submit" disabled={queryLoading}>
            {queryLoading ? 'Asking…' : 'Ask AI'}
          </button>
          {user && (
            <button type="button" className="btn-sm" onClick={saveToProfile} disabled={profileSaving || !form.date_of_birth || !form.place_of_birth}>
              {profileSaving ? 'Saving…' : profileSaved ? 'Saved' : 'Save to profile'}
            </button>
          )}
        </div>
        {error && <div className="login-error" style={{ marginTop: '0.5rem' }}>{error}</div>}
      </form>

      {result && (
        <div className="card" style={{ marginTop: '1.5rem' }}>
          <h3>AI Response</h3>
          <pre style={{ margin: 0, fontSize: '0.9rem', whiteSpace: 'pre-wrap', maxHeight: 400, overflow: 'auto' }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}

      {vedikaHealth && (
        <div className="card" style={{ marginTop: '1.5rem', maxWidth: 500 }}>
          <h3>Vedika Health</h3>
          <pre style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
            {JSON.stringify(vedikaHealth, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
