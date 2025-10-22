import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { signup } from '../services/api';
import styles from './Login.module.css';

export default function Signup() {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    password: '',
    accountType: 'individual',
    organizationName: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const signupData = {
        name: formData.name,
        email: formData.email,
        password: formData.password,
        account_type: formData.accountType,
      };

      if (formData.accountType === 'organization') {
        signupData.organization_name = formData.organizationName;
      }

      await signup(signupData);
      navigate('/login', {
        state: { message: 'Account created successfully! Please login.' },
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Signup failed. Please check your information.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.container}>
      <div className={styles.card}>
        <div className={styles.header}>
          <h1 className={styles.logo}>VoiceRAG</h1>
          <p className={styles.subtitle}>Create your account</p>
        </div>

        {error && <div className={styles.error}>{error}</div>}

        <form onSubmit={handleSubmit} className={styles.form}>
          <div className={styles.inputGroup}>
            <label htmlFor="accountType" className={styles.label}>
              Account Type
            </label>
            <select
              id="accountType"
              name="accountType"
              value={formData.accountType}
              onChange={handleChange}
              className={styles.input}
              required
            >
              <option value="individual">Individual</option>
              <option value="organization">Organization</option>
            </select>
          </div>

          {formData.accountType === 'organization' && (
            <div className={styles.inputGroup}>
              <label htmlFor="organizationName" className={styles.label}>
                Organization Name
              </label>
              <input
                id="organizationName"
                type="text"
                name="organizationName"
                value={formData.organizationName}
                onChange={handleChange}
                className={styles.input}
                placeholder="Acme Corp"
                required
              />
            </div>
          )}

          <div className={styles.inputGroup}>
            <label htmlFor="name" className={styles.label}>
              Full Name
            </label>
            <input
              id="name"
              type="text"
              name="name"
              value={formData.name}
              onChange={handleChange}
              className={styles.input}
              placeholder="John Doe"
              required
              autoFocus
            />
          </div>

          <div className={styles.inputGroup}>
            <label htmlFor="email" className={styles.label}>
              Email
            </label>
            <input
              id="email"
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              className={styles.input}
              placeholder="you@example.com"
              required
            />
          </div>

          <div className={styles.inputGroup}>
            <label htmlFor="password" className={styles.label}>
              Password
            </label>
            <input
              id="password"
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              className={styles.input}
              placeholder="••••••••"
              required
              minLength={8}
            />
            <span style={{ fontSize: '12px', color: 'rgba(0, 0, 0, 0.5)', fontFamily: 'Space Grotesk, sans-serif', letterSpacing: '0.5px' }}>
              Minimum 8 characters, 1 uppercase, 1 number
            </span>
          </div>

          <button type="submit" className={styles.button} disabled={loading}>
            {loading ? 'Creating account...' : 'Sign Up'}
          </button>
        </form>

        <div className={styles.footer}>
          Already have an account?{' '}
          <Link to="/login" className={styles.link}>
            Login
          </Link>
        </div>
      </div>
    </div>
  );
}
