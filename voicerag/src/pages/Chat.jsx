import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { sendChatMessage } from '../services/api';
import { useWhisperVoice } from '../hooks/useWhisperVoice';
import VoiceOrb from '../components/VoiceOrb';
import FileUpload from '../components/FileUpload';
import FileManager from '../components/FileManager';
import styles from './Chat.module.css';

export default function Chat() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [fileId, setFileId] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState('');

  const {
    isListening,
    isSpeaking,
    inSession,
    liveTranscript,
    startSession,
    endSession,
    speak,
    stopSpeaking,
    getTranscript,
    clearTranscript,
    pauseListening,
    resumeListening,
  } = useWhisperVoice();

  const messagesEndRef = useRef(null);
  const processingTranscriptRef = useRef(false);

  const getOrbState = () => {
    if (processing) return 'processing';
    if (isSpeaking) return 'speaking';
    if (isListening) return 'listening';
    if (inSession) return 'session';
    return 'idle';
  };

  const handleUploadSuccess = (result) => {
    setFileId(result.file_id);
    setMessages([
      {
        role: 'assistant',
        content: `File "${result.filename}" uploaded successfully! Click the orb to start a voice conversation.`,
      },
    ]);
  };

  const handleOrbClick = () => {
    if (!inSession) {
      // Start session - no file required!
      console.log('[Chat] Starting voice session');
      startSession();
    }
    // Note: We don't stop on click anymore - use the X button to end session
  };

  const handleEndSession = () => {
    console.log('[Chat] Ending voice session');
    endSession();
    processingTranscriptRef.current = false;
  };

  const handleInterrupt = () => {
    console.log('[Chat] User interrupted AI speech');
    stopSpeaking();
  };

  // Handle sending message - wrapped in useCallback for stability
  const handleSendMessage = useCallback(async (query) => {
    console.log('[Chat] 📤 handleSendMessage called with query:', query);

    if (!query || !query.trim()) {
      console.error('[Chat] ❌ Query is empty!');
      return;
    }

    // 🔴 PAUSE MICROPHONE IMMEDIATELY - critical to prevent listening during processing
    console.log('[Chat] 🔴 PAUSING microphone for processing');
    pauseListening();

    setError('');
    setProcessing(true);

    // Clear transcript
    clearTranscript();

    // Add user message to chat
    const userMessage = { role: 'user', content: query };
    setMessages((prev) => [...prev, userMessage]);

    try {
      console.log('[Chat] Calling backend API...');

      // Send to backend
      const response = await sendChatMessage(query, 'file', fileId || null);
      console.log('[Chat] ✅ Got response from backend');

      // Add assistant message
      const assistantMessage = {
        role: 'assistant',
        content: response.response,
        sources: response.sources,
      };
      setMessages((prev) => [...prev, assistantMessage]);

      // Speak the response (speak() will handle resuming mic after TTS + delay)
      console.log('[Chat] 🔊 Speaking response...');
      speak(response.response);

    } catch (err) {
      const errorMsg = err.response?.data?.detail || 'Failed to get response';
      setError(errorMsg);
      console.error('[Chat] ❌ Error:', errorMsg);

      // Add error as assistant message
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${errorMsg}`,
        },
      ]);

      // On error, resume listening after delay since speak() won't be called
      setTimeout(() => {
        console.log('[Chat] 🟢 Error occurred, resuming listening after delay');
        resumeListening();
      }, 1500);

    } finally {
      setProcessing(false);
    }
  }, [fileId, pauseListening, clearTranscript, speak, resumeListening]);

  // Handle manual "Process Now" button
  const handleProcessNow = useCallback(() => {
    console.log('[Chat] 🎯 User manually triggered processing');

    // Prevent double-processing
    if (processingTranscriptRef.current || processing) {
      console.log('[Chat] ⚠️ Already processing, ignoring click');
      return;
    }

    const transcript = getTranscript();

    if (!transcript || !transcript.trim()) {
      console.log('[Chat] ⚠️ No transcript to process');
      return;
    }

    console.log('[Chat] ✅ Processing transcript immediately:', transcript);
    processingTranscriptRef.current = true;

    // Process the message
    handleSendMessage(transcript);

    // Reset processing flag after a delay
    setTimeout(() => {
      processingTranscriptRef.current = false;
    }, 1000);
  }, [processing, getTranscript, handleSendMessage]);

  const handleLogout = () => {
    endSession();
    logout();
    navigate('/login');
  };

  const handleFileDeleted = (deletedFileId) => {
    // If the deleted file was the active file, clear it
    if (fileId === deletedFileId) {
      setFileId(null);
      setMessages([]);
      endSession();
    }
  };

  // Listen for Whisper transcription completion
  useEffect(() => {
    const handleWhisperTranscription = (event) => {
      const { text } = event.detail;

      if (!text || !text.trim()) {
        console.log('[Chat] ⚠️ Empty transcription, ignoring');
        return;
      }

      if (processingTranscriptRef.current || processing) {
        console.log('[Chat] ⚠️ Already processing, ignoring transcription');
        return;
      }

      console.log('[Chat] ✅ Whisper transcription complete, processing:', text);
      processingTranscriptRef.current = true;

      // Process the message
      handleSendMessage(text);

      // Reset processing flag after a delay
      setTimeout(() => {
        processingTranscriptRef.current = false;
      }, 1000);
    };

    window.addEventListener('whisperTranscriptionComplete', handleWhisperTranscription);

    return () => {
      window.removeEventListener('whisperTranscriptionComplete', handleWhisperTranscription);
    };
  }, [processing, handleSendMessage]);

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.logo}>VoiceRAG</div>
        <div className={styles.userInfo}>
          <span className={styles.userName}>{user?.name}</span>
          <button onClick={handleLogout} className={styles.logoutButton}>
            Logout
          </button>
        </div>
      </div>

      <div className={styles.main}>
        {/* Always show chat - no need to upload first */}
        <div className={styles.chatSection}>

          {/* Mode Indicator */}
          <div style={{
            textAlign: 'center',
            padding: '16px',
            marginBottom: '20px',
            background: fileId ? 'rgba(0, 200, 100, 0.1)' : 'rgba(100, 100, 100, 0.1)',
            border: `2px solid ${fileId ? 'rgba(0, 200, 100, 0.5)' : 'rgba(100, 100, 100, 0.3)'}`,
            borderRadius: '12px',
            fontFamily: 'Rajdhani, sans-serif',
            fontWeight: '700',
            fontSize: '16px',
            textTransform: 'uppercase',
            letterSpacing: '2px',
            color: fileId ? '#00aa66' : '#666666'
          }}>
            {fileId ? '📄 Document Chat Mode' : '💬 General Chat Mode'}
            <div style={{ fontSize: '12px', marginTop: '8px', opacity: 0.7, textTransform: 'none', letterSpacing: '1px' }}>
              {fileId ? 'Chatting with your uploaded document' : 'Upload a file to enable document chat'}
            </div>
          </div>

          {/* File Manager - Select existing file */}
          {!fileId && (
            <div style={{ marginBottom: '30px' }}>
              <h3 className={styles.sectionTitle} style={{ fontSize: '18px' }}>Select a File or Upload New</h3>
              <FileManager
                onFileDeleted={handleFileDeleted}
                onFileSelected={(selectedFileId) => {
                  setFileId(selectedFileId);
                  setMessages([
                    {
                      role: 'assistant',
                      content: 'File selected! Click the orb to start a voice conversation.',
                    },
                  ]);
                }}
              />
              <div style={{ marginTop: '20px' }}>
                <FileUpload onUploadSuccess={handleUploadSuccess} />
              </div>
            </div>
          )}

          {/* Chat Section - Always visible */}
          <div className={styles.chatSection}>
            {/* Voice Orb */}
            <div className={styles.voiceSection}>
              <VoiceOrb
                state={getOrbState()}
                onClick={handleOrbClick}
                onEndSession={handleEndSession}
                inSession={inSession}
              />

              {/* Live Transcript Display */}
              {isListening && liveTranscript && (
                <div style={{
                  marginTop: '24px',
                  padding: '20px 24px',
                  background: 'rgba(0, 200, 255, 0.1)',
                  border: '2px solid rgba(0, 200, 255, 0.5)',
                  borderRadius: '12px',
                  color: '#0088cc',
                  fontFamily: 'Space Grotesk, monospace',
                  fontSize: '16px',
                  fontWeight: '500',
                  textAlign: 'center',
                  minHeight: '60px',
                  boxShadow: '0 0 20px rgba(0, 200, 255, 0.2)',
                }}>
                  <div style={{ fontSize: '12px', textTransform: 'uppercase', letterSpacing: '2px', marginBottom: '8px', opacity: 0.8 }}>
                    🎤 You're saying:
                  </div>
                  <div style={{ fontSize: '18px', fontWeight: '600' }}>
                    "{liveTranscript}"
                  </div>
                </div>
              )}

              {/* Control Buttons */}
              <div style={{ display: 'flex', gap: '16px', justifyContent: 'center', marginTop: '24px' }}>
                {/* Interrupt Button (only shown when AI is speaking) */}
                {isSpeaking && (
                  <button
                    onClick={handleInterrupt}
                    style={{
                      padding: '14px 32px',
                      background: 'transparent',
                      border: '2px solid #000000',
                      color: '#000000',
                      fontFamily: 'Rajdhani, sans-serif',
                      fontSize: '14px',
                      fontWeight: '700',
                      textTransform: 'uppercase',
                      letterSpacing: '2px',
                      cursor: 'pointer',
                      transition: 'all 0.3s ease',
                      borderRadius: '0',
                    }}
                    onMouseEnter={(e) => {
                      e.target.style.background = '#000000';
                      e.target.style.color = '#ffffff';
                      e.target.style.boxShadow = '0 0 20px rgba(0, 0, 0, 0.3)';
                    }}
                    onMouseLeave={(e) => {
                      e.target.style.background = 'transparent';
                      e.target.style.color = '#000000';
                      e.target.style.boxShadow = 'none';
                    }}
                  >
                    🤚 Interrupt
                  </button>
                )}

                {/* Process Now Button (only shown when listening and has transcript) */}
                {isListening && liveTranscript && !isSpeaking && !processing && (
                  <button
                    onClick={handleProcessNow}
                    style={{
                      padding: '14px 32px',
                      background: 'transparent',
                      border: '2px solid #00aa66',
                      color: '#00aa66',
                      fontFamily: 'Rajdhani, sans-serif',
                      fontSize: '14px',
                      fontWeight: '700',
                      textTransform: 'uppercase',
                      letterSpacing: '2px',
                      cursor: 'pointer',
                      transition: 'all 0.3s ease',
                      borderRadius: '0',
                    }}
                    onMouseEnter={(e) => {
                      e.target.style.background = '#00aa66';
                      e.target.style.color = '#ffffff';
                      e.target.style.boxShadow = '0 0 20px rgba(0, 170, 102, 0.3)';
                    }}
                    onMouseLeave={(e) => {
                      e.target.style.background = 'transparent';
                      e.target.style.color = '#00aa66';
                      e.target.style.boxShadow = 'none';
                    }}
                  >
                    ✅ Process Now
                  </button>
                )}
              </div>

              {/* Processing Indicator */}
              {processing && (
                <div style={{
                  marginTop: '24px',
                  padding: '20px 24px',
                  background: 'rgba(0, 0, 0, 0.05)',
                  border: '2px solid rgba(0, 0, 0, 0.3)',
                  borderRadius: '12px',
                  color: '#000000',
                  fontFamily: 'Space Grotesk, monospace',
                  fontSize: '16px',
                  fontWeight: '600',
                  textAlign: 'center',
                  animation: 'pulse 1.5s ease-in-out infinite',
                  boxShadow: '0 0 20px rgba(0, 0, 0, 0.1)',
                }}>
                  <div style={{ fontSize: '14px', textTransform: 'uppercase', letterSpacing: '2px' }}>
                    📤 Processing...
                  </div>
                </div>
              )}
            </div>

            {/* Instructions */}
            {!inSession && messages.length === 0 && (
              <div style={{
                textAlign: 'center',
                color: 'rgba(0, 0, 0, 0.7)',
                fontSize: '14px',
                fontFamily: 'Space Grotesk, sans-serif',
                marginBottom: '20px',
                padding: '16px',
                background: 'rgba(0, 0, 0, 0.03)',
                border: '1px solid rgba(0, 0, 0, 0.15)',
                letterSpacing: '0.5px'
              }}>
                Click the orb to start a conversation. The orb animations show when you're speaking, when AI is processing, and when AI is responding. Click X to end the session.
              </div>
            )}

            {/* Messages */}
            <div>
              <h2 className={styles.sectionTitle}>Conversation</h2>
              <div className={styles.messagesSection}>
                {messages.length === 0 ? (
                  <div className={styles.emptyState}>
                    Click the orb to start a voice conversation with your document
                  </div>
                ) : (
                  messages.map((message, index) => (
                    <div
                      key={index}
                      className={`${styles.message} ${
                        message.role === 'user'
                          ? styles.userMessage
                          : styles.assistantMessage
                      }`}
                    >
                      <div className={styles.messageRole}>{message.role}</div>
                      <div className={styles.messageContent}>
                        {message.content}
                      </div>
                      {message.sources && message.sources.length > 0 && (
                        <div className={styles.sources}>
                          Sources:{' '}
                          {message.sources.map((source, idx) => (
                            <span key={idx} className={styles.sourceTag}>
                              {source}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))
                )}
                <div ref={messagesEndRef} />
              </div>

              {error && <div className={styles.error}>{error}</div>}
            </div>

            {/* Change/Upload file button */}
            {fileId && (
              <button
              onClick={() => {
                endSession();
                setFileId(null);
                setMessages([]);
              }}
              style={{
                marginTop: '20px',
                padding: '12px 28px',
                background: 'transparent',
                border: '2px solid rgba(0, 0, 0, 0.3)',
                color: 'rgba(0, 0, 0, 0.8)',
                fontFamily: 'Rajdhani, sans-serif',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '2px',
                cursor: 'pointer',
                transition: 'all 0.3s ease',
              }}
              onMouseEnter={(e) => {
                e.target.style.borderColor = '#000000';
                e.target.style.color = '#000000';
                e.target.style.boxShadow = '0 0 15px rgba(0, 0, 0, 0.2)';
              }}
              onMouseLeave={(e) => {
                e.target.style.borderColor = 'rgba(0, 0, 0, 0.3)';
                e.target.style.color = 'rgba(0, 0, 0, 0.8)';
                e.target.style.boxShadow = 'none';
              }}
            >
              Change File
            </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
