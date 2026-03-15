import { useState, useEffect } from 'react';
import { apiGet, apiPost } from '../api/client';

export default function Wallet() {
  const [userId, setUserId] = useState('');
  const [wallet, setWallet] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [addAmount, setAddAmount] = useState(100);
  const [addCoupon, setAddCoupon] = useState('');
  const [addLoading, setAddLoading] = useState(false);

  const loadWallet = () => {
    if (!userId) return;
    setLoading(true);
    setError('');
    apiGet(`/wallet/${userId}`)
      .then((w) => {
        setWallet(w);
        return apiGet(`/wallet/${userId}/transactions`);
      })
      .then(setTransactions)
      .catch((e) => {
        setError(e.message);
        setWallet(null);
        setTransactions([]);
      })
      .finally(() => setLoading(false));
  };

  const handleAddBalance = async (e) => {
    e.preventDefault();
    setAddLoading(true);
    setError('');
    try {
      const w = await apiPost('/wallet/add', {
        user_id: Number(userId),
        amount: addAmount,
        coupon_code: addCoupon || undefined,
      });
      setWallet(w);
      loadWallet();
    } catch (e) {
      setError(e.message);
    } finally {
      setAddLoading(false);
    }
  };

  return (
    <div className="page">
      <h1>Wallet</h1>
      <p className="page-desc">View and manage user wallets</p>
      <div className="form-inline" style={{ marginBottom: '1.5rem' }}>
        <input
          type="number"
          placeholder="User ID"
          value={userId}
          onChange={(e) => setUserId(e.target.value)}
        />
        <button onClick={loadWallet} disabled={loading || !userId}>Load</button>
      </div>
      {error && <div className="login-error" style={{ marginBottom: '1rem' }}>{error}</div>}
      {wallet && (
        <>
          <div className="cards-grid">
            <div className="card">
              <span className="card-icon">💰</span>
              <h3>Balance</h3>
              <p className="card-value">₹{wallet.balance?.toFixed(2) ?? '0.00'}</p>
            </div>
          </div>
          <form onSubmit={handleAddBalance} className="form-card" style={{ marginTop: '1.5rem', maxWidth: 400 }}>
            <h3>Add Balance</h3>
            <label>Amount</label>
            <input type="number" min="0.01" step="0.01" value={addAmount} onChange={(e) => setAddAmount(Number(e.target.value))} />
            <label>Coupon (optional)</label>
            <input placeholder="Code" value={addCoupon} onChange={(e) => setAddCoupon(e.target.value)} />
            <button type="submit" disabled={addLoading}>{addLoading ? 'Adding…' : 'Add'}</button>
          </form>
          <h3 style={{ marginTop: '2rem' }}>Transactions</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>ID</th><th>Amount</th><th>Type</th><th>Coupon</th><th>Cashback</th><th>Date</th></tr>
              </thead>
              <tbody>
                {transactions.map((t) => (
                  <tr key={t.id}>
                    <td>{t.id}</td>
                    <td>₹{t.amount}</td>
                    <td>{t.type}</td>
                    <td>{t.coupon_code || '—'}</td>
                    <td>{t.cashback ? `₹${t.cashback}` : '—'}</td>
                    <td>{t.created_at ? new Date(t.created_at).toLocaleString() : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {!wallet && !loading && userId && <p className="page-desc">No wallet found. Click Load after entering User ID.</p>}
    </div>
  );
}
