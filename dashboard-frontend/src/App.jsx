import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Users from './pages/Users';
import Panchang from './pages/Panchang';
import Kundali from './pages/Kundali';
import Matching from './pages/Matching';
import Payment from './pages/Payment';
import Wallet from './pages/Wallet';
import AIConfiguration from './pages/AIConfiguration';
import SystemUser from './pages/SystemUser';
import Rashifal from './pages/Rashifal';
import Notifications from './pages/Notifications';
import './App.css';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="users" element={<Users />} />
        <Route path="panchang" element={<Panchang />} />
        <Route path="rashifal" element={<Rashifal />} />
        <Route path="notifications" element={<Notifications />} />
        <Route path="kundali" element={<Kundali />} />
        <Route path="matching" element={<Matching />} />
        <Route path="payment" element={<Payment />} />
        <Route path="wallet" element={<Wallet />} />
        <Route path="ai-configuration" element={<AIConfiguration />} />
        <Route path="system-user" element={<SystemUser />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
