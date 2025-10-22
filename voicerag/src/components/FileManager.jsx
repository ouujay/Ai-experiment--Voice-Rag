import { useState, useEffect } from 'react';
import { listFiles, deleteFile } from '../services/api';
import styles from './FileManager.module.css';

export default function FileManager({ onFileDeleted, onFileSelected }) {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    loadFiles();
  }, []);

  const loadFiles = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await listFiles();
      setFiles(response.files || []);
    } catch (err) {
      setError('Failed to load files');
      console.error('Error loading files:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (fileId) => {
    if (!confirm('Are you sure you want to delete this file? This will remove all its data from the system.')) {
      return;
    }

    try {
      setDeletingId(fileId);
      setError('');
      await deleteFile(fileId);

      // Remove from list
      setFiles(files.filter(f => f.id !== fileId));

      // Notify parent
      if (onFileDeleted) {
        onFileDeleted(fileId);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to delete file');
      console.error('Error deleting file:', err);
    } finally {
      setDeletingId(null);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  if (loading) {
    return (
      <div className={styles.container}>
        <h3 className={styles.title}>Your Files</h3>
        <div className={styles.loading}>Loading files...</div>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      <h3 className={styles.title}>Your Files ({files.length})</h3>

      {error && <div className={styles.error}>{error}</div>}

      {files.length === 0 ? (
        <div className={styles.emptyState}>
          No files uploaded yet. Upload a file to get started.
        </div>
      ) : (
        <div className={styles.fileList}>
          {files.map((file) => (
            <div key={file.id} className={styles.fileItem}>
              <div className={styles.fileInfo}>
                <div className={styles.fileName}>{file.filename}</div>
                <div className={styles.fileDetails}>
                  <span className={styles.fileType}>{file.file_type.toUpperCase()}</span>
                  <span className={styles.separator}>•</span>
                  <span className={styles.fileSize}>{formatFileSize(file.file_size)}</span>
                  <span className={styles.separator}>•</span>
                  <span className={styles.fileDate}>{formatDate(file.created_at)}</span>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                {onFileSelected && (
                  <button
                    onClick={() => onFileSelected(file.id)}
                    style={{
                      padding: '8px 16px',
                      background: 'rgba(0, 200, 100, 0.1)',
                      border: '2px solid rgba(0, 200, 100, 0.5)',
                      color: '#00aa66',
                      fontFamily: 'Rajdhani, sans-serif',
                      fontSize: '13px',
                      fontWeight: '700',
                      textTransform: 'uppercase',
                      letterSpacing: '1px',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                      borderRadius: '6px',
                      whiteSpace: 'nowrap',
                    }}
                    onMouseEnter={(e) => {
                      e.target.style.background = '#00aa66';
                      e.target.style.color = '#ffffff';
                      e.target.style.boxShadow = '0 2px 8px rgba(0, 200, 100, 0.3)';
                    }}
                    onMouseLeave={(e) => {
                      e.target.style.background = 'rgba(0, 200, 100, 0.1)';
                      e.target.style.color = '#00aa66';
                      e.target.style.boxShadow = 'none';
                    }}
                  >
                    ✅ Select
                  </button>
                )}
                <button
                  onClick={() => handleDelete(file.id)}
                  className={styles.deleteButton}
                  disabled={deletingId === file.id}
                >
                  {deletingId === file.id ? 'Deleting...' : '🗑️ Delete'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
