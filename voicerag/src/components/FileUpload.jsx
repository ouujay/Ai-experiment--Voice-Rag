import { useState, useRef } from 'react';
import { uploadFile } from '../services/api';
import styles from './FileUpload.module.css';

export default function FileUpload({ onUploadSuccess }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [dragActive, setDragActive] = useState(false);

  const fileInputRef = useRef(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (selectedFile) => {
    setError('');
    setSuccess('');

    // Validate file type
    const allowedTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/vnd.openxmlformats-officedocument.presentationml.presentation'];
    if (!allowedTypes.includes(selectedFile.type)) {
      setError('Please upload a PDF, DOCX, or PPTX file');
      return;
    }

    // Validate file size (50MB)
    if (selectedFile.size > 50 * 1024 * 1024) {
      setError('File size must be less than 50MB');
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setError('');
    setSuccess('');

    try {
      const result = await uploadFile(file, (progressPercent) => {
        setProgress(progressPercent);
      });

      setSuccess(`File uploaded successfully! ${result.chunks_created} chunks created.`);

      if (onUploadSuccess) {
        onUploadSuccess(result);
      }

      // Reset after 2 seconds
      setTimeout(() => {
        setFile(null);
        setProgress(0);
        setSuccess('');
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const handleRemove = () => {
    setFile(null);
    setProgress(0);
    setError('');
    setSuccess('');
  };

  return (
    <div>
      {!file ? (
        <div
          className={`${styles.uploadArea} ${dragActive ? styles.dragActive : ''}`}
          onClick={() => fileInputRef.current?.click()}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
        >
          <div className={styles.uploadIcon}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M7 16a4 4 4 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
          </div>
          <p className={styles.uploadText}>
            Click to upload or drag and drop
          </p>
          <p className={styles.uploadSubtext}>
            PDF, DOCX, PPTX (max 50MB)
          </p>
          <input
            ref={fileInputRef}
            type="file"
            className={styles.fileInput}
            accept=".pdf,.docx,.pptx"
            onChange={(e) => e.target.files[0] && handleFileChange(e.target.files[0])}
          />
        </div>
      ) : (
        <div>
          <div className={styles.uploadedFile}>
            <div className={styles.fileInfo}>
              <div className={styles.fileName}>{file.name}</div>
              <div className={styles.fileSize}>
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </div>
              {uploading && (
                <div className={styles.progressBar}>
                  <div
                    className={styles.progressFill}
                    style={{ width: `${progress}%` }}
                  />
                </div>
              )}
            </div>
            {!uploading && (
              <button onClick={handleRemove} className={styles.removeButton}>
                Remove
              </button>
            )}
          </div>

          {!uploading && !success && (
            <button
              onClick={handleUpload}
              className="mt-4 w-full py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-semibold rounded-lg hover:shadow-lg transition"
            >
              Upload File
            </button>
          )}
        </div>
      )}

      {error && <div className={styles.error}>{error}</div>}
      {success && <div className={styles.success}>{success}</div>}
    </div>
  );
}
