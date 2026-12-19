
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../api/axios';

interface Listing {
  id: number;
  name: string;
  description: string;
  category: string;
  image: string | null;
  quantity: number;
  original_price: string;
  current_price: string;
  expiry_date: string;
}

interface AdminData {
  statistics: {
    total_users: number;
    vendors: number;
    buyers: number;
    charities: number;
    total_listings: number;
    total_claims: number;
    total_charity_allocations: number;
  };
  users: {
    id: number;
    username: string;
    email: string;
    role: string;
  }[];
  listings: Listing[];
  claims: {
    id: number;
    listing: string;
    buyer: string;
    claimed_at: string;
  }[];
  charity_allocations: {
    id: number;
    listing: string;
    charity: string;
    allocated_at: string;
  }[];
}

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [listings, setListings] = useState<Listing[]>([]);
  const [adminData, setAdminData] = useState<AdminData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [claimingId, setClaimingId] = useState<number | null>(null);

  // Vendor listing form state
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('OTHER');
  const [image, setImage] = useState<File | null>(null);
  const [imageInputKey, setImageInputKey] = useState(0);
  const [quantity, setQuantity] = useState('1');
  const [price, setPrice] = useState('');
  const [expiry, setExpiry] = useState('');

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const loadListings = async () => {
    try {
      setLoading(true);

      let response;

      if (user?.role === 'CHARITY') {
        response = await api.get('/listings/charity/');
      } else if (user?.role === 'VENDOR') {
        response = await api.get('/listings/my-listings/');
      } else {
        response = await api.get('/listings/');
      }

      setListings(response.data);
      setError('');
    } catch {
      setError('Could not load food listings.');
    } finally {
      setLoading(false);
    }
  };

  const loadAdminData = async () => {
    try {
      setLoading(true);
      const response = await api.get('/auth/admin/overview/');
      setAdminData(response.data);
      setError('');
    } catch (err: any) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Could not load admin dashboard.'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (
      user?.role === 'VENDOR' ||
      user?.role === 'BUYER' ||
      user?.role === 'CHARITY'
    ) {
      loadListings();
    }

    if (user?.role === 'ADMIN') {
      loadAdminData();
    }
  }, [user]);

  const handleCreateListing = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMessage('');

    try {
      const formData = new FormData();

      formData.append('name', name);
      formData.append('description', description);
      formData.append('category', category);
      formData.append('quantity', quantity);
      formData.append('original_price', price);
      formData.append(
        'expiry_date',
        new Date(expiry).toISOString()
      );

      if (image) {
        formData.append('image', image);
      }

      await api.post('/listings/', formData);

      setMessage('Food listing created successfully!');
      setName('');
      setDescription('');
      setCategory('OTHER');
      setImage(null);
      setImageInputKey((previous) => previous + 1);
      setQuantity('1');
      setPrice('');
      setExpiry('');

      await loadListings();
    } catch (err: any) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Could not create listing.'
      );
    }
  };

  const handleClaim = async (listingId: number) => {
    setError('');
    setMessage('');
    setClaimingId(listingId);

    try {
      await api.post(`/listings/${listingId}/claim/`);
      setMessage('Food listing claimed successfully!');
      await loadListings();
    } catch (err: any) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Could not claim this listing.'
      );
      await loadListings();
    } finally {
      setClaimingId(null);
    }
  };

  const handleAllocate = async (listingId: number) => {
    setError('');
    setMessage('');
    setClaimingId(listingId);

    try {
      await api.post(`/listings/charity/${listingId}/allocate/`);
      setMessage('Food donation allocated successfully!');
      await loadListings();
    } catch (err: any) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Could not allocate this donation.'
      );
      await loadListings();
    } finally {
      setClaimingId(null);
    }
  };

  if (!user) return null;

  const sectionStyle = {
    border: '1px solid #ccc',
    padding: '1rem',
    marginBottom: '1rem',
    borderRadius: 8,
  };

  const statStyle = {
    border: '1px solid #ccc',
    padding: '1rem',
    borderRadius: 8,
    textAlign: 'center' as const,
  };

  const formatCategory = (value: string) => {
    const categories: Record<string, string> = {
      FRUITS: 'Fruits',
      VEGETABLES: 'Vegetables',
      BAKERY: 'Bakery',
      DAIRY: 'Dairy',
      MEALS: 'Prepared Meals',
      SNACKS: 'Snacks',
      MEAT: 'Meat',
      SEAFOOD: 'Seafood',
      OTHER: 'Other',
    };

    return categories[value] || value;
  };

  const renderListingImage = (listing: Listing) => {
    if (!listing.image) return null;

    const backendUrl = (
      api.defaults.baseURL || window.location.origin
    ).replace(/\/api\/?$/, '/');

    const imageUrl = new URL(listing.image, backendUrl).toString();

    return (
      <img
        src={imageUrl}
        alt={listing.name}
        style={{
          width: '100%',
          maxWidth: 250,
          height: 180,
          objectFit: 'cover',
          borderRadius: 8,
        }}
      />
    );
  };

  return (
    <div style={{
      maxWidth: 1000,
      margin: '2rem auto',
      padding: '1rem',
      fontFamily: 'sans-serif'
    }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <h1>
          {user.role === 'VENDOR' && 'Vendor Dashboard'}
          {user.role === 'BUYER' && 'Buyer Dashboard'}
          {user.role === 'CHARITY' && 'Charity Dashboard'}
          {user.role === 'ADMIN' && 'Admin Control Panel'}
        </h1>

        <button onClick={handleLogout}>Log Out</button>
      </div>

      <p>
        Welcome, <strong>{user.username}</strong> ({user.email})
      </p>

      {user.organization_name && (
        <p>Organization: {user.organization_name}</p>
      )}

      <hr />

      {/* VENDOR */}
      {user.role === 'VENDOR' && (
        <>
          <h2>Create Food Listing</h2>

          <form onSubmit={handleCreateListing}>
            <p>
              <label htmlFor="food-name">Food name</label><br />
              <input
                id="food-name"
                required
                value={name}
                onChange={e => setName(e.target.value)}
              />
            </p>

            <p>
              <label htmlFor="food-description">Description</label><br />
              <textarea
                id="food-description"
                required
                value={description}
                onChange={e => setDescription(e.target.value)}
              />
            </p>

            <p>
              <label htmlFor="food-category">Food Category</label><br />
              <select
                id="food-category"
                value={category}
                onChange={e => setCategory(e.target.value)}
                required
              >
                <option value="FRUITS">Fruits</option>
                <option value="VEGETABLES">Vegetables</option>
                <option value="BAKERY">Bakery</option>
                <option value="DAIRY">Dairy</option>
                <option value="MEALS">Prepared Meals</option>
                <option value="SNACKS">Snacks</option>
                <option value="MEAT">Meat</option>
                <option value="SEAFOOD">Seafood</option>
                <option value="OTHER">Other</option>
              </select>
            </p>

            <p>
              <label htmlFor="food-image">Food Image (optional)</label><br />
              <input
                key={imageInputKey}
                id="food-image"
                type="file"
                accept="image/*"
                onChange={e => setImage(e.target.files?.[0] || null)}
              />
              {image && <span> Selected: {image.name}</span>}
            </p>

            <p>
              <label htmlFor="food-quantity">Quantity</label><br />
              <input
                id="food-quantity"
                required
                type="number"
                min="1"
                value={quantity}
                onChange={e => setQuantity(e.target.value)}
              />
            </p>

            <p>
              <label htmlFor="food-price">Original price (Rs.)</label><br />
              <input
                id="food-price"
                required
                type="number"
                min="0.01"
                step="0.01"
                value={price}
                onChange={e => setPrice(e.target.value)}
              />
            </p>

            <p>
              <label htmlFor="food-expiry">Expiry date and time</label><br />
              <input
                id="food-expiry"
                required
                type="datetime-local"
                value={expiry}
                onChange={e => setExpiry(e.target.value)}
              />
            </p>

            <button type="submit">Create Food Listing</button>
          </form>

          {message && <p style={{ color: 'green' }}>{message}</p>}
          {error && <p style={{ color: 'red' }}>{error}</p>}

          <h2>My Food Listings</h2>

          {loading && <p>Loading listings...</p>}

          {!loading && listings.length === 0 && (
            <p>You haven't created any food listings yet.</p>
          )}

          {listings.map(listing => (
            <div key={listing.id} style={sectionStyle}>
              <h3>{listing.name}</h3>
              {renderListingImage(listing)}
              <p>{listing.description}</p>
              <p>Category: {formatCategory(listing.category)}</p>
              <p>Quantity: {listing.quantity}</p>
              <p>Original price: Rs. {listing.original_price}</p>
              <p>Current price: Rs. {listing.current_price}</p>
              <p>Expires: {new Date(listing.expiry_date).toLocaleString()}</p>
            </div>
          ))}
        </>
      )}

      {/* BUYER */}
      {user.role === 'BUYER' && (
        <>
          <h2>My Account</h2>

          <button onClick={() => navigate('/my-claims')}>
            View My Claims
          </button>

          <h2>Available Food Listings</h2>

          {message && <p style={{ color: 'green' }}>{message}</p>}
          {error && <p style={{ color: 'red' }}>{error}</p>}
          {loading && <p>Loading listings...</p>}

          {!loading && listings.length === 0 && (
            <p>No available food listings.</p>
          )}

          {listings.map(listing => (
            <div key={listing.id} style={sectionStyle}>
              <h3>{listing.name}</h3>
              {renderListingImage(listing)}
              <p>{listing.description}</p>
              <p>Category: {formatCategory(listing.category)}</p>
              <p>Quantity: {listing.quantity}</p>
              <p>Original price: Rs. {listing.original_price}</p>
              <p>Discounted price: Rs. {listing.current_price}</p>
              <p>Expires: {new Date(listing.expiry_date).toLocaleString()}</p>

              <button
                onClick={() => handleClaim(listing.id)}
                disabled={claimingId === listing.id}
              >
                {claimingId === listing.id ? 'Claiming...' : 'Claim Food'}
              </button>
            </div>
          ))}
        </>
      )}

      {/* CHARITY */}
      {user.role === 'CHARITY' && (
        <>
          <h2>Food Available for Charities</h2>
          <p>These listings have 2 hours or less remaining before expiry.</p>

          {message && <p style={{ color: 'green' }}>{message}</p>}
          {error && <p style={{ color: 'red' }}>{error}</p>}
          {loading && <p>Loading eligible donations...</p>}

          {!loading && listings.length === 0 && (
            <p>No eligible donations.</p>
          )}

          {listings.map(listing => (
            <div key={listing.id} style={sectionStyle}>
              <h3>{listing.name}</h3>
              {renderListingImage(listing)}
              <p>{listing.description}</p>
              <p>Category: {formatCategory(listing.category)}</p>
              <p>Quantity: {listing.quantity}</p>
              <p>Original price: Rs. {listing.original_price}</p>
              <p>Current price: Rs. {listing.current_price}</p>
              <p>Expires: {new Date(listing.expiry_date).toLocaleString()}</p>

              <button
                onClick={() => handleAllocate(listing.id)}
                disabled={claimingId === listing.id}
              >
                {claimingId === listing.id ? 'Allocating...' : 'Allocate Food'}
              </button>
            </div>
          ))}
        </>
      )}

      {/* ADMIN */}
      {user.role === 'ADMIN' && (
        <>
          <h2>Platform Overview</h2>

          {loading && <p>Loading admin data...</p>}
          {error && <p style={{ color: 'red' }}>{error}</p>}

          {adminData && (
            <>
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
                gap: '1rem',
                marginBottom: '2rem'
              }}>
                <div style={statStyle}>
                  <h3>{adminData.statistics.total_users}</h3>
                  <p>Total Users</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.vendors}</h3>
                  <p>Vendors</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.buyers}</h3>
                  <p>Buyers</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.charities}</h3>
                  <p>Charities</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.total_listings}</h3>
                  <p>Food Listings</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.total_claims}</h3>
                  <p>Claims</p>
                </div>

                <div style={statStyle}>
                  <h3>{adminData.statistics.total_charity_allocations}</h3>
                  <p>Charity Allocations</p>
                </div>
              </div>

              <h2>Registered Users</h2>

              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr>
                      <th style={{ border: '1px solid #ccc', padding: 8 }}>ID</th>
                      <th style={{ border: '1px solid #ccc', padding: 8 }}>Username</th>
                      <th style={{ border: '1px solid #ccc', padding: 8 }}>Email</th>
                      <th style={{ border: '1px solid #ccc', padding: 8 }}>Role</th>
                    </tr>
                  </thead>

                  <tbody>
                    {adminData.users.map(item => (
                      <tr key={item.id}>
                        <td style={{ border: '1px solid #ccc', padding: 8 }}>{item.id}</td>
                        <td style={{ border: '1px solid #ccc', padding: 8 }}>{item.username}</td>
                        <td style={{ border: '1px solid #ccc', padding: 8 }}>{item.email}</td>
                        <td style={{ border: '1px solid #ccc', padding: 8 }}>{item.role}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h2>Food Listings</h2>

              {adminData.listings.map(item => (
                <div key={item.id} style={sectionStyle}>
                  <h3>{item.name}</h3>
                  {renderListingImage(item)}
                  <p>Category: {formatCategory(item.category)}</p>
                  <p>Quantity: {item.quantity}</p>
                  <p>Current price: Rs. {item.current_price}</p>
                  <p>Expires: {new Date(item.expiry_date).toLocaleString()}</p>
                </div>
              ))}

              <h2>Buyer Claims</h2>

              {adminData.claims.map(item => (
                <div key={item.id} style={sectionStyle}>
                  <p>Food: {item.listing}</p>
                  <p>Buyer: {item.buyer}</p>
                  <p>Claimed: {new Date(item.claimed_at).toLocaleString()}</p>
                </div>
              ))}

              <h2>Charity Allocations</h2>

              {adminData.charity_allocations.map(item => (
                <div key={item.id} style={sectionStyle}>
                  <p>Food: {item.listing}</p>
                  <p>Charity: {item.charity}</p>
                  <p>Allocated: {new Date(item.allocated_at).toLocaleString()}</p>
                </div>
              ))}

              <button onClick={loadAdminData}>Refresh Dashboard</button>
            </>
          )}
        </>
      )}
    </div>
  );
}
