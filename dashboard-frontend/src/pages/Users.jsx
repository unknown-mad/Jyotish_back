import { useState, useEffect } from 'react';
import { apiGet, apiPost, apiPatch } from '../api/client';

export default function Users() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', email: '', mobile: '', date_of_birth: '', birth_time: '', birth_place: '' });
  const [editingId, setEditingId] = useState(null);

  const load = () => {
    setLoading(true);
    apiGet('/users/')
      .then(setUsers)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiPost('/users/', form);
      setShowForm(false);
      setForm({ name: '', email: '', mobile: '', date_of_birth: '', birth_time: '', birth_place: '' });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    if (!editingId) return;
    setError('');
    try {
      await apiPatch(`/users/${editingId}`, form);
      setEditingId(null);
      setForm({ name: '', email: '', mobile: '', date_of_birth: '', birth_time: '', birth_place: '' });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const startEdit = (u) => {
    setEditingId(u.id);
    setForm({
      name: u.name || '',
      email: u.email || '',
      mobile: u.mobile || '',
      date_of_birth: u.date_of_birth || '',
      birth_time: u.birth_time || '',
      birth_place: u.birth_place || '',
    });
  };

  return (
    <div className="page">
      <h1>Users</h1>
      <p className="page-desc">Manage users and birth details</p>
      {error && <div className="login-error" style={{ marginBottom: '1rem' }}>{error}</div>}
      <button className="btn-primary" onClick={() => { setShowForm(true); setEditingId(null); }}>
        Add User
      </button>
      {showForm && (
        <form onSubmit={handleCreate} className="form-card" style={{ marginTop: '1.5rem' }}>
          <h3>Create User</h3>
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <input placeholder="Mobile" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} />
          <input placeholder="DOB (YYYY-MM-DD)" value={form.date_of_birth} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} />
          <input placeholder="Birth time" value={form.birth_time} onChange={(e) => setForm({ ...form, birth_time: e.target.value })} />
          <input placeholder="Birth place" value={form.birth_place} onChange={(e) => setForm({ ...form, birth_place: e.target.value })} />
          <div className="form-actions">
            <button type="submit">Create</button>
            <button type="button" onClick={() => setShowForm(false)}>Cancel</button>
          </div>
        </form>
      )}
      {editingId && (
        <form onSubmit={handleUpdate} className="form-card" style={{ marginTop: '1.5rem' }}>
          <h3>Edit User</h3>
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <input placeholder="Mobile" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} />
          <input placeholder="DOB" value={form.date_of_birth} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} />
          <input placeholder="Birth time" value={form.birth_time} onChange={(e) => setForm({ ...form, birth_time: e.target.value })} />
          <input placeholder="Birth place" value={form.birth_place} onChange={(e) => setForm({ ...form, birth_place: e.target.value })} />
          <div className="form-actions">
            <button type="submit">Update</button>
            <button type="button" onClick={() => setEditingId(null)}>Cancel</button>
          </div>
        </form>
      )}
      {loading ? (
        <p className="page-desc">Loading users…</p>
      ) : (
        <div className="table-wrap" style={{ marginTop: '1.5rem' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Email</th>
                <th>Mobile</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td>{u.name || '—'}</td>
                  <td>{u.email || '—'}</td>
                  <td>{u.mobile || '—'}</td>
                  <td>
                    <button className="btn-sm" onClick={() => startEdit(u)}>Edit</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
