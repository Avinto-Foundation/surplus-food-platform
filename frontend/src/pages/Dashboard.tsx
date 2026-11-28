import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!user) return null;

  return (
    <div style={{ maxWidth: 640, margin: '2rem auto', fontFamily: 'sans-serif' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1>
          {user.role === 'VENDOR' && 'Vendor Dashboard'}
          {user.role === 'BUYER' && 'Buyer Map View Placeholder'}
          {user.role === 'CHARITY' && 'Charity Pickup Dashboard'}
          {user.role === 'ADMIN' && 'Admin Control Panel'}
        </h1>
        <button onClick={handleLogout}>Log Out</button>
      </div>

      <p>Welcome, <strong>{user.username}</strong> ({user.email})</p>
      {user.organization_name && <p><strong>Organization:</strong> {user.organization_name}</p>}
      <hr />

      {user.role === 'VENDOR' && (
        <p>Manage your surplus food listings and dynamic time-decay pricing here.</p>
      )}
      {user.role === 'BUYER' && (
        <p>Interactive map of nearby discounted food offers will load here in Sprint 2.</p>
      )}
      {user.role === 'CHARITY' && (
        <p>View and claim end-of-window surplus food donations from nearby vendors.</p>
      )}
      {user.role === 'ADMIN' && (
        <p>Verify vendors and charities, monitor listings, and manage platform settings.</p>
      )}
    </div>
  );
}
