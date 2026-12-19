
import { useEffect, useState } from 'react';
import api from '../api/axios';

interface Claim {
  id: number;
  name: string;
  description: string;
  category: string;
  quantity: number;
  original_price: string;
  current_price: string;
  expiry_date: string;
  claimed_at: string;
}

const MyClaims = () => {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadClaims = async () => {
      try {
        const response = await api.get('/listings/my-claims/');
        setClaims(response.data);
      } catch {
        setError('Could not load your claims. Please try again.');
      } finally {
        setLoading(false);
      }
    };

    loadClaims();
  }, []);

  if (loading) return <p>Loading your claims...</p>;
  if (error) return <p>{error}</p>;

  return (
    <div>
      <h1>My Claims</h1>

      {claims.length === 0 ? (
        <p>You haven't claimed any food listings yet.</p>
      ) : (
        <div>
          {claims.map((claim) => (
            <div
              key={claim.id}
              style={{
                border: '1px solid #ddd',
                borderRadius: '8px',
                padding: '16px',
                marginBottom: '12px',
              }}
            >
              <h3>{claim.name}</h3>
              <p>{claim.description}</p>
              <p>Category: {claim.category}</p>
              <p>Quantity: {claim.quantity}</p>
              <p>Price: {claim.current_price}</p>
              <p>Expiry: {claim.expiry_date}</p>
              <p>
                Claimed on:{' '}
                {new Date(claim.claimed_at).toLocaleString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default MyClaims;
