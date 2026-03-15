import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { apiPost } from '../api/client';
import './Login.css';

export default function Login() {
  const [step, setStep] = useState('identifier');
  const [identifier, setIdentifier] = useState('');
  const [otp, setOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { setToken } = useAuth();
  const navigate = useNavigate();

  const isEmail = identifier.includes('@');

  const handleSendOtp = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await apiPost('/auth/otp/send', isEmail ? { email: identifier } : { mobile: identifier });
      setStep('otp');
    } catch (err) {
      setError(err.message || 'Failed to send OTP');
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await apiPost('/auth/otp/verify', {
        ...(isEmail ? { email: identifier } : { mobile: identifier }),
        otp,
      });
      setToken(res.token);
      navigate('/');
    } catch (err) {
      setError(err.message || 'Invalid OTP');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <h1>Jyotish Admin</h1>
        <p className="login-sub">Sign in with email or mobile</p>
        {error && <div className="login-error">{error}</div>}
        {step === 'identifier' ? (
          <form onSubmit={handleSendOtp}>
            <input
              type="text"
              placeholder={isEmail || identifier.includes('@') ? 'Email' : 'Mobile (e.g. 9876543210)'}
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              required
            />
            <button type="submit" disabled={loading}>
              {loading ? 'Sending…' : 'Send OTP'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleVerify}>
            <input
              type="text"
              placeholder="6-digit OTP"
              value={otp}
              onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
              maxLength={6}
              required
            />
            <button type="submit" disabled={loading || otp.length !== 6}>
              {loading ? 'Verifying…' : 'Verify'}
            </button>
            <button type="button" className="btn-back" onClick={() => setStep('identifier')}>
              Change number/email
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
