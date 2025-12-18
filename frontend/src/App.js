import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const fetchDashboardData = async () => {
    try {
      setError(null);
      const response = await axios.get(`${BACKEND_URL}/api/analytics/dashboard`);
      setDashboardData(response.data);
      setLastUpdated(new Date().toLocaleTimeString());
      setLoading(false);
    } catch (err) {
      console.error('Error fetching dashboard data:', err);
      setError('Failed to fetch data. Make sure backend is running.');
      setLoading(false);
    }
  };

  // Fetch data on component mount
  useEffect(() => {
    fetchDashboardData();
  }, []);

  // Auto-refresh every 10 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      fetchDashboardData();
    }, 10000);

    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <p>Loading analytics dashboard...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <h2>⚠️ Error</h2>
        <p>{error}</p>
        <button onClick={fetchDashboardData}>Retry</button>
      </div>
    );
  }

  const analytics = dashboardData?.analytics || {};
  const quality = dashboardData?.quality || {};
  const anomalies = dashboardData?.anomalies || {};
  const transactions = dashboardData?.recent_transactions || [];
  const cryptoPrices = dashboardData?.crypto_prices || [];

  // Prepare chart data
  const categoryData = Object.entries(analytics.revenue_by_category || {}).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    revenue: value
  }));

  const topProductsData = Object.entries(analytics.top_products || {}).map(([name, value]) => ({
    name: name.length > 30 ? name.substring(0, 30) + '...' : name,
    sold: value
  }));

  const transactionTimeline = transactions.slice(0, 10).reverse().map((txn, idx) => ({
    time: `T${idx + 1}`,
    amount: txn.total_amount
  }));

  return (
    <div className="App">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <h1>🛒 E-Commerce Analytics Dashboard</h1>
          <p className="subtitle">Real-time data pipeline monitoring</p>
          <div className="last-updated">
            Last updated: {lastUpdated}
          </div>
        </div>
      </header>

      {/* Metrics Cards */}
      <div className="metrics-container">
        <div className="metric-card revenue">
          <div className="metric-icon">💰</div>
          <div className="metric-content">
            <h3>Total Revenue</h3>
            <p className="metric-value">${analytics.total_revenue?.toLocaleString() || 0}</p>
            <span className="metric-label">Lifetime revenue</span>
          </div>
        </div>

        <div className="metric-card transactions">
          <div className="metric-icon">📊</div>
          <div className="metric-content">
            <h3>Transactions</h3>
            <p className="metric-value">{analytics.total_transactions || 0}</p>
            <span className="metric-label">Total orders</span>
          </div>
        </div>

        <div className="metric-card quality">
          <div className="metric-icon">✅</div>
          <div className="metric-content">
            <h3>Data Quality</h3>
            <p className="metric-value">{(quality.overall_quality_score * 100).toFixed(0)}%</p>
            <span className="metric-label">Quality score</span>
          </div>
        </div>

        <div className="metric-card anomalies">
          <div className="metric-icon">⚠️</div>
          <div className="metric-content">
            <h3>Anomalies</h3>
            <p className="metric-value">{anomalies.anomalies_detected || 0}</p>
            <span className="metric-label">Detected issues</span>
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="charts-container">
        <div className="chart-card">
          <h2>📈 Revenue by Category</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={categoryData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="revenue" fill="#8884d8" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h2>📊 Transaction Timeline</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={transactionTimeline}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="amount" stroke="#82ca9d" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h2>🏆 Top 5 Products</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topProductsData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" />
              <YAxis type="category" dataKey="name" width={150} />
              <Tooltip />
              <Legend />
              <Bar dataKey="sold" fill="#ffc658" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Data Quality Panel */}
      <div className="quality-panel">
        <h2>✅ Data Quality Report</h2>
        <div className="quality-details">
          <div className="quality-item">
            <span>Products Quality:</span>
            <strong>{(quality.products?.quality_score * 100).toFixed(0)}%</strong>
          </div>
          <div className="quality-item">
            <span>Transactions Quality:</span>
            <strong>{(quality.transactions?.quality_score * 100).toFixed(0)}%</strong>
          </div>
          <div className="quality-item">
            <span>Valid Records:</span>
            <strong>{quality.products?.valid_records + quality.transactions?.valid_records}</strong>
          </div>
        </div>
      </div>

      {/* Crypto Prices */}
      <div className="crypto-section">
        <h2>💎 Cryptocurrency Prices</h2>
        <div className="crypto-grid">
          {cryptoPrices.slice(0, 5).map((crypto, idx) => (
            <div key={idx} className="crypto-card">
              <h4>{crypto.name} ({crypto.symbol?.toUpperCase()})</h4>
              <p className="crypto-price">${crypto.current_price?.toLocaleString()}</p>
              <span className={crypto.price_change_24h >= 0 ? 'positive' : 'negative'}>
                {crypto.price_change_24h >= 0 ? '↑' : '↓'} {Math.abs(crypto.price_change_24h).toFixed(2)}%
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Anomalies Table */}
      {anomalies.details && anomalies.details.length > 0 && (
        <div className="anomalies-section">
          <h2>⚠️ Detected Anomalies</h2>
          <table className="anomalies-table">
            <thead>
              <tr>
                <th>Transaction ID</th>
                <th>Amount</th>
                <th>Reason</th>
                <th>Severity</th>
              </tr>
            </thead>
            <tbody>
              {anomalies.details.slice(0, 5).map((anomaly, idx) => (
                <tr key={idx}>
                  <td>{anomaly.transaction_id}</td>
                  <td>${anomaly.total_amount}</td>
                  <td>{anomaly.reason}</td>
                  <td>
                    <span className={`severity ${anomaly.severity}`}>
                      {anomaly.severity}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Footer */}
      <footer className="footer">
        <p>🚀 Real-Time E-Commerce Analytics Platform | Data updates every 5 minutes</p>
      </footer>
    </div>
  );
}

export default App;