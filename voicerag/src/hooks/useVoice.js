import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Custom hook for voice recognition and synthesis with continuous conversation mode
 * Uses Web Speech API with Voice Activity Detection
 */
export const useVoice = () => {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [inSession, setInSession] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [interimTranscript, setInterimTranscript] = useState('');

  const recognitionRef = useRef(null);
  const synthesisRef = useRef(window.speechSynthesis);
  const silenceTimeoutRef = useRef(null);
  const shouldRestartRef = useRef(false);
  const networkErrorCountRef = useRef(0);
  const isStartingRef = useRef(false);

  // Silence detection timeout (ms)
  const SILENCE_TIMEOUT = 2000;
  const MAX_NETWORK_ERRORS = 3;

  useEffect(() => {
    // Check if browser supports speech recognition
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      console.error('Speech recognition not supported');
      return;
    }

    // Initialize speech recognition
    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onstart = () => {
      console.log('[Voice] Recognition started');
      isStartingRef.current = false;
      networkErrorCountRef.current = 0; // Reset on successful start
      setIsListening(true);
    };

    recognition.onresult = (event) => {
      let interim = '';
      let final = '';

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcriptText = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          final += transcriptText + ' ';
        } else {
          interim += transcriptText;
        }
      }

      if (final) {
        setTranscript((prev) => prev + final);
        // Clear any existing silence timeout
        if (silenceTimeoutRef.current) {
          clearTimeout(silenceTimeoutRef.current);
        }
      }

      setInterimTranscript(interim);

      // In continuous session mode, detect silence after final result
      if (final && shouldRestartRef.current) {
        // Set timeout to detect end of speech
        if (silenceTimeoutRef.current) {
          clearTimeout(silenceTimeoutRef.current);
        }

        silenceTimeoutRef.current = setTimeout(() => {
          console.log('[Voice] Silence detected, processing speech');
          // Trigger speech processing (will be handled by parent component)
          window.dispatchEvent(new CustomEvent('voiceSilenceDetected'));
        }, SILENCE_TIMEOUT);
      }
    };

    recognition.onerror = (event) => {
      console.error('[Voice] Recognition error:', event.error);

      // Handle network errors specially
      if (event.error === 'network') {
        networkErrorCountRef.current += 1;

        if (networkErrorCountRef.current >= MAX_NETWORK_ERRORS) {
          console.error('[Voice] Too many network errors. Stopping session.');
          alert('Voice recognition network error. Please check:\n1. Internet connection\n2. Firewall settings\n3. Try using Chrome browser\n\nClick the X button to stop the session.');
          shouldRestartRef.current = false;
          setIsListening(false);
          return;
        }
      }

      // Don't stop session on error, try to restart
      if (shouldRestartRef.current && event.error !== 'aborted') {
        console.log('[Voice] Attempting to restart recognition after error');
        isStartingRef.current = false; // Reset flag
        setTimeout(() => {
          if (shouldRestartRef.current && recognitionRef.current && !isStartingRef.current) {
            isStartingRef.current = true;
            try {
              recognitionRef.current.start();
            } catch (err) {
              console.error('[Voice] Failed to restart:', err);
              isStartingRef.current = false;
            }
          }
        }, 500);
      } else {
        setIsListening(false);
        isStartingRef.current = false;
      }
    };

    recognition.onend = () => {
      console.log('[Voice] Recognition ended');

      // Auto-restart if in continuous session mode
      if (shouldRestartRef.current) {
        console.log('[Voice] Auto-restarting recognition for continuous session');
        isStartingRef.current = false; // Reset flag
        // Don't set listening to false during auto-restart - keeps state stable
        setTimeout(() => {
          if (shouldRestartRef.current && recognitionRef.current && !isStartingRef.current) {
            isStartingRef.current = true;
            try {
              recognitionRef.current.start();
            } catch (err) {
              console.error('[Voice] Failed to restart:', err);
              setIsListening(false);
              isStartingRef.current = false;
            }
          }
        }, 300);
      } else {
        // Only set to false if we're not in continuous mode
        setIsListening(false);
        isStartingRef.current = false;
      }
    };

    recognitionRef.current = recognition;

    return () => {
      if (recognitionRef.current) {
        shouldRestartRef.current = false;
        recognitionRef.current.stop();
      }
      if (silenceTimeoutRef.current) {
        clearTimeout(silenceTimeoutRef.current);
      }
    };
  }, []);

  // Start a continuous conversation session
  const startSession = useCallback(() => {
    if (recognitionRef.current && !inSession) {
      console.log('[Voice] Starting continuous session');

      // Reset network error count
      networkErrorCountRef.current = 0;

      // Stop any ongoing speech
      if (isSpeaking) {
        synthesisRef.current.cancel();
        setIsSpeaking(false);
      }

      setTranscript('');
      setInterimTranscript('');
      setInSession(true);
      shouldRestartRef.current = true;
      isStartingRef.current = true;

      try {
        recognitionRef.current.start();
      } catch (err) {
        console.error('[Voice] Failed to start recognition:', err);
        isStartingRef.current = false;
        alert('Failed to start voice recognition. Please check microphone permissions.');
      }
    }
  }, [inSession, isSpeaking]);

  // End the continuous conversation session
  const endSession = useCallback(() => {
    console.log('[Voice] Ending continuous session');
    shouldRestartRef.current = false;
    setInSession(false);

    if (silenceTimeoutRef.current) {
      clearTimeout(silenceTimeoutRef.current);
      silenceTimeoutRef.current = null;
    }

    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop();
    }

    if (isSpeaking) {
      synthesisRef.current.cancel();
      setIsSpeaking(false);
    }

    setTranscript('');
    setInterimTranscript('');
  }, [isListening, isSpeaking]);

  // Legacy: Start listening (one-time, not continuous)
  const startListening = useCallback(() => {
    if (recognitionRef.current && !isListening) {
      // Stop any ongoing speech
      if (isSpeaking) {
        synthesisRef.current.cancel();
        setIsSpeaking(false);
      }

      setTranscript('');
      setInterimTranscript('');
      shouldRestartRef.current = false;

      try {
        recognitionRef.current.start();
      } catch (err) {
        console.error('[Voice] Failed to start listening:', err);
      }
    }
  }, [isListening, isSpeaking]);

  // Stop listening
  const stopListening = useCallback(() => {
    shouldRestartRef.current = false;

    if (silenceTimeoutRef.current) {
      clearTimeout(silenceTimeoutRef.current);
      silenceTimeoutRef.current = null;
    }

    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop();
    }
  }, [isListening]);

  // Speak text (pauses listening during speech)
  const speak = useCallback((text) => {
    if (!text) return;

    console.log('[Voice] Speaking:', text.substring(0, 50) + '...');

    // Pause listening while speaking
    if (isListening && recognitionRef.current) {
      shouldRestartRef.current = true; // Remember to restart after speaking
      recognitionRef.current.stop();
    }

    // Cancel any ongoing speech
    synthesisRef.current.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    utterance.lang = 'en-US';

    utterance.onstart = () => {
      console.log('[Voice] Speech synthesis started');
      setIsSpeaking(true);
    };

    utterance.onend = () => {
      console.log('[Voice] Speech synthesis ended');
      setIsSpeaking(false);

      // Resume listening if in session mode
      if (inSession && shouldRestartRef.current && recognitionRef.current) {
        console.log('[Voice] Resuming listening after speech');
        setTimeout(() => {
          if (shouldRestartRef.current) {
            try {
              recognitionRef.current.start();
            } catch (err) {
              console.error('[Voice] Failed to resume listening:', err);
            }
          }
        }, 500); // Small delay before resuming
      }
    };

    utterance.onerror = (event) => {
      console.error('[Voice] Speech synthesis error:', event.error);
      setIsSpeaking(false);

      // Try to resume listening even on error
      if (inSession && shouldRestartRef.current && recognitionRef.current) {
        setTimeout(() => {
          if (shouldRestartRef.current) {
            try {
              recognitionRef.current.start();
            } catch (err) {
              console.error('[Voice] Failed to resume listening:', err);
            }
          }
        }, 500);
      }
    };

    synthesisRef.current.speak(utterance);
  }, [isListening, inSession]);

  // Stop speaking
  const stopSpeaking = useCallback(() => {
    synthesisRef.current.cancel();
    setIsSpeaking(false);
  }, []);

  // Clear transcript
  const clearTranscript = useCallback(() => {
    setTranscript('');
    setInterimTranscript('');

    if (silenceTimeoutRef.current) {
      clearTimeout(silenceTimeoutRef.current);
      silenceTimeoutRef.current = null;
    }
  }, []);

  return {
    isListening,
    isSpeaking,
    inSession,
    transcript: transcript + interimTranscript,
    finalTranscript: transcript,
    startListening,
    stopListening,
    startSession,
    endSession,
    speak,
    stopSpeaking,
    clearTranscript,
  };
};
