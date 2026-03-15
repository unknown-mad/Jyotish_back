import { useState } from 'react';
import { apiPost } from '../api/client';

export default function Payment() {
  const [amount, setAmount] = useState(500);
  const [planId, setPlanId] = useState('basic');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleInitiate = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setLoading(true);
    try {
      const res = await apiPost('/payment/initiate', {
        amount,
        currency: 'INR',
        plan_id: planId,
      });
      setResult(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>Payment</h1>
      <p className="page-desc">Initiate payment for subscriptions</p>
      {error && <div className="login-error" style={{ marginBottom: '1rem' }}>{error}</div>}
      <form onSubmit={handleInitiate} className="form-card" style={{ maxWidth: 400 }}>
        <h3>Initiate Payment</h3>
        <label>Amount (INR)</label>
        <input
          type="number"
          min="1"
          value={amount}
          onChange={(e) => setAmount(Number(e.target.value))}
        />
        <label>Plan ID</label>
        <select value={planId} onChange={(e) => setPlanId(e.target.value)}>
          <option value="basic">Basic</option>
          <option value="premium">Premium</option>
          <option value="yearly">Yearly</option>
        </select>
        <button type="submit" disabled={loading}>{loading ? 'Processing…' : 'Initiate'}</button>
      </form>
      {result && (
        <div className="card" style={{ marginTop: '1.5rem', maxWidth: 400 }}>
          <h3>Payment initiated</h3>
          <p><strong>Payment ID:</strong> {result.payment_id}</p>
          <p><strong>Amount:</strong> ₹{result.amount}</p>
          <p><strong>Status:</strong> {result.status}</p>
        </div>
      )}
    </div>
  );
}
