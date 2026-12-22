// ============================================================================
// ML MODEL MONITORING DASHBOARD - REACT FRONTEND COMPONENT
// Upload Interface + Real-time Testing Display
// ============================================================================

import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8001';

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
};

const formatTimestamp = (ts) => {
  return new Date(ts).toLocaleString();
};

// ============================================================================
// CUSTOM HOOKS
// ============================================================================

const useModelUpload = () => {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState(null);

  const uploadModel = useCallback(async (file, modelName, modelType, framework) => {
    setUploading(true);
    setUploadError(null);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('model_name', modelName);
      formData.append('model_type', modelType);
      formData.append('framework', framework);

      const response = await axios.post(
        `${API_BASE_URL}/api/models/upload`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            const percentCompleted = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total
            );
            setUploadProgress(percentCompleted);
          },
        }
      );

      setUploading(false);
      return response.data;
    } catch (error) {
      setUploadError(error.response?.data?.detail || error.message);
      setUploading(false);
      throw error;
    }
  }, []);

  return { uploadModel, uploading, uploadProgress, uploadError };
};

const useTestResults = (modelId, pollInterval = 3000) => {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isPolling, setIsPolling] = useState(false);

  const fetchResults = useCallback(async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE_URL}/api/models/${modelId}/results`);
      setResults(response.data);
      setError(null);
      
      // Stop polling if results are ready
      if (response.data.metrics) {
        setIsPolling(false);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [modelId]);

  useEffect(() => {
    if (!modelId) return;
    
    // Initial fetch
    fetchResults();
    
    // Setup polling
    setIsPolling(true);
    const interval = setInterval(fetchResults, pollInterval);
    
    return () => clearInterval(interval);
  }, [modelId, fetchResults, pollInterval]);

  return { results, loading, error, isPolling, refetch: fetchResults };
};

const useDashboardMetrics = (pollInterval = 5000) => {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        setLoading(true);
        const response = await axios.get(`${API_BASE_URL}/api/metrics/dashboard`);
        setMetrics(response.data);
        setError(null);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchMetrics();
    const interval = setInterval(fetchMetrics, pollInterval);
    
    return () => clearInterval(interval);
  }, [pollInterval]);

  return { metrics, loading, error };
};

// ============================================================================
// COMPONENTS
// ============================================================================

// Model Upload Card
const ModelUploadCard = ({ onUploadSuccess }) => {
  const [file, setFile] = useState(null);
  const [modelName, setModelName] = useState('my_model');
  const [modelType, setModelType] = useState('classification');
  const [framework, setFramework] = useState('sklearn');
  const { uploadModel, uploading, uploadProgress, uploadError } = useModelUpload();

  const handleFileChange = (e) => {
    const selectedFile = e.target.files?.[0];
    setFile(selectedFile);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      alert('Please select a model file');
      return;
    }

    try {
      const response = await uploadModel(file, modelName, modelType, framework);
      onUploadSuccess(response.model_id);
      setFile(null);
      setModelName('my_model');
    } catch (err) {
      console.error('Upload failed:', err);
    }
  };

  return (
    <div className="card 3d-card">
      <div className="card__body">
        <h3 className="card-title">📤 Upload Model</h3>
        
        <form onSubmit={handleSubmit} className="form-stack">
          <div className="form-group">
            <label className="form-label">Model Name</label>
            <input
              type="text"
              className="form-control"
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              placeholder="my_classifier"
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Type</label>
              <select
                className="form-control"
                value={modelType}
                onChange={(e) => setModelType(e.target.value)}
              >
                <option value="classification">Classification</option>
                <option value="regression">Regression</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Framework</label>
              <select
                className="form-control"
                value={framework}
                onChange={(e) => setFramework(e.target.value)}
              >
                <option value="sklearn">scikit-learn</option>
                <option value="tensorflow">TensorFlow</option>
                <option value="pytorch">PyTorch</option>
              </select>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Model File (.pkl, .joblib)</label>
            <div className="file-input-wrapper">
              <input
                type="file"
                className="file-input"
                onChange={handleFileChange}
                accept=".pkl,.joblib,.pickle"
                disabled={uploading}
              />
              <span className="file-name">
                {file?.name || 'Choose file...'}
              </span>
            </div>
          </div>

          {file && (
            <div className="file-info">
              <span>📦 {formatFileSize(file.size)}</span>
            </div>
          )}

          {uploadError && (
            <div className="alert alert-error">
              ❌ {uploadError}
            </div>
          )}

          {uploading && (
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{ width: `${uploadProgress}%` }}
              />
              <span className="progress-text">{uploadProgress}%</span>
            </div>
          )}

          <button
            type="submit"
            className="btn btn--primary btn--full-width"
            disabled={uploading || !file}
          >
            {uploading ? `Uploading... ${uploadProgress}%` : '🚀 Upload & Test'}
          </button>
        </form>
      </div>
    </div>
  );
};

// Test Results Panel
const TestResultsPanel = ({ modelId }) => {
  const { results, loading, isPolling } = useTestResults(modelId);

  if (!modelId) {
    return (
      <div className="card">
        <div className="card__body text-center">
          <p className="text-muted">Upload a model to see test results</p>
        </div>
      </div>
    );
  }

  if (loading && !results) {
    return (
      <div className="card">
        <div className="card__body">
          <div className="spinner-center">
            <div className="spinner"></div>
            <p>Running comprehensive tests...</p>
          </div>
        </div>
      </div>
    );
  }

  if (!results || results.status === 'no_results') {
    return (
      <div className="card">
        <div className="card__body">
          <p className="text-muted">No results yet</p>
        </div>
      </div>
    );
  }

  if (results.error) {
    return (
      <div className="card">
        <div className="card__body">
          <div className="alert alert-error">
            ❌ Testing failed: {results.error}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card__body">
        <div className="results-header">
          <h3>🧪 Test Results: {results.model_id}</h3>
          {isPolling && <span className="status-badge status--warning">Testing...</span>}
        </div>

        <div className="results-grid">
          {/* Performance Metrics */}
          <div className="results-section">
            <h4 className="section-title">📊 Performance Metrics</h4>
            <div className="metrics-table">
              {results.metrics &&
                Object.entries(results.metrics).map(([key, value]) => (
                  <div key={key} className="metric-row">
                    <span className="metric-label">{key}</span>
                    <span className="metric-value">
                      {(value * 100).toFixed(2)}%
                    </span>
                  </div>
                ))}
            </div>
          </div>

          {/* Feature Importance */}
          {results.feature_importance && Object.keys(results.feature_importance).length > 0 && (
            <div className="results-section">
              <h4 className="section-title">⭐ Feature Importance</h4>
              <div className="importance-bars">
                {Object.entries(results.feature_importance)
                  .slice(0, 8)
                  .map(([feature, importance]) => (
                    <div key={feature} className="importance-bar-item">
                      <span className="feature-name">{feature}</span>
                      <div className="bar-container">
                        <div
                          className="bar-fill"
                          style={{
                            width: `${Math.min(importance * 100, 100)}%`,
                          }}
                        />
                      </div>
                      <span className="bar-value">
                        {(importance * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Drift Analysis */}
          {results.drift_analysis && (
            <div className="results-section">
              <h4 className="section-title">📈 Drift Analysis</h4>
              <div className="drift-info">
                <div className="drift-status">
                  {results.drift_analysis.drift_detected ? (
                    <>
                      <span className="status-badge status--warning">
                        ⚠️ Drift Detected
                      </span>
                      <p className="severity">
                        Severity: <strong>{results.drift_analysis.severity}</strong>
                      </p>
                    </>
                  ) : (
                    <span className="status-badge status--success">
                      ✓ No Drift
                    </span>
                  )}
                </div>

                {results.drift_analysis.affected_features?.length > 0 && (
                  <div className="affected-features">
                    <h5>Affected Features:</h5>
                    <div className="feature-tags">
                      {results.drift_analysis.affected_features.map((f) => (
                        <span key={f} className="tag tag--warning">
                          {f}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Recommendations */}
          {results.recommendations && (
            <div className="results-section">
              <h4 className="section-title">💡 Recommendations</h4>
              <div className="recommendations-list">
                {results.recommendations.map((rec, idx) => (
                  <div key={idx} className="recommendation-item">
                    <span className="rec-icon">
                      {rec.includes('✓') ? '✅' : rec.includes('⚠') ? '⚠️' : '💡'}
                    </span>
                    <span>{rec}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="results-footer">
          <span className="timestamp">
            Tested: {formatTimestamp(results.timestamp)}
          </span>
          <span className="duration">
            Duration: {results.test_duration_seconds?.toFixed(2)}s
          </span>
        </div>
      </div>
    </div>
  );
};

// Dashboard Summary
const DashboardSummary = () => {
  const { metrics, loading } = useDashboardMetrics();

  if (loading) {
    return (
      <div className="metrics-grid">
        <div className="metric-card skeleton" />
        <div className="metric-card skeleton" />
        <div className="metric-card skeleton" />
        <div className="metric-card skeleton" />
      </div>
    );
  }

  if (!metrics?.summary) {
    return null;
  }

  const healthColor =
    metrics.summary.health_status === 'healthy'
      ? 'status--success'
      : 'status--warning';

  return (
    <div className="metrics-grid">
      <div className="metric-card 3d-card">
        <div className="metric-card__icon">📊</div>
        <div className="metric-card__content">
          <div className="metric-card__label">Avg. Accuracy</div>
          <div className="metric-card__value">
            {(metrics.summary.average_accuracy * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      <div className="metric-card 3d-card">
        <div className="metric-card__icon">📈</div>
        <div className="metric-card__content">
          <div className="metric-card__label">Avg. F1 Score</div>
          <div className="metric-card__value">
            {(metrics.summary.average_f1_score * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      <div className="metric-card 3d-card">
        <div className="metric-card__icon">🚨</div>
        <div className="metric-card__content">
          <div className="metric-card__label">Models with Drift</div>
          <div className="metric-card__value">
            {metrics.summary.models_with_drift}/{metrics.summary.total_tests}
          </div>
        </div>
      </div>

      <div className="metric-card 3d-card">
        <div className="metric-card__icon">💚</div>
        <div className="metric-card__content">
          <div className="metric-card__label">System Health</div>
          <div className={`metric-card__value ${healthColor}`}>
            {metrics.summary.health_status.toUpperCase()}
          </div>
        </div>
      </div>
    </div>
  );
};

// ============================================================================
// MAIN DASHBOARD COMPONENT
// ============================================================================

export default function MLMonitoringDashboard() {
  const [selectedModelId, setSelectedModelId] = useState(null);
  const [allModels, setAllModels] = useState([]);

  const handleUploadSuccess = (modelId) => {
    setSelectedModelId(modelId);
  };

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/api/models/list`);
        setAllModels(response.data.models);
      } catch (err) {
        console.error('Failed to fetch models:', err);
      }
    };

    fetchModels();
    const interval = setInterval(fetchModels, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="dashboard-container">
      {/* Header */}
      <header className="dashboard-header">
        <div className="header-content">
          <div className="header-left">
            <h1 className="header-title">🚀 ML Model Monitoring</h1>
            <p className="header-subtitle">
              Upload, test & deploy with confidence
            </p>
          </div>
          <div className="header-right">
            <div className="live-clock">
              {new Date().toLocaleTimeString()}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="dashboard-main">
        <div className="container">
          {/* Dashboard Summary */}
          <section className="section">
            <h2 className="section-heading">Dashboard Overview</h2>
            <DashboardSummary />
          </section>

          {/* Upload & Results Grid */}
          <section className="section">
            <div className="upload-results-grid">
              <ModelUploadCard onUploadSuccess={handleUploadSuccess} />
              <TestResultsPanel modelId={selectedModelId} />
            </div>
          </section>

          {/* Recent Models */}
          {allModels.length > 0 && (
            <section className="section">
              <h2 className="section-heading">Recent Models</h2>
              <div className="models-list">
                {allModels.slice(0, 5).map((model) => (
                  <div
                    key={model.model_id}
                    className="model-item"
                    onClick={() => setSelectedModelId(model.model_id)}
                  >
                    <div className="model-item__icon">📦</div>
                    <div className="model-item__content">
                      <div className="model-item__name">{model.model_name}</div>
                      <div className="model-item__meta">
                        {formatFileSize(model.file_size_bytes)} •{' '}
                        {model.model_type}
                      </div>
                    </div>
                    {model.has_results && (
                      <span className="model-item__badge">✓</span>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

