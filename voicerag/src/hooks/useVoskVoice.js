import { useState, useEffect, useRef, useCallback } from 'react';
import { createModel } from 'vosk-browser';

/**
 * Vosk-based voice recognition hook (works offline!)
 * No transcript recording - only voice activity detection
 * Everything communicated through orb animations
 */
export const useVoskVoice = () => {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [inSession, setInSession] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState(''); // NEW: Show what user is saying

  const modelRef = useRef(null);
  const recognizerRef = useRef(null);
  const audioContextRef = useRef(null);
  const shouldRestartRef = useRef(false);
  const silenceTimeoutRef = useRef(null);
  const synthesisRef = useRef(window.speechSynthesis);
  const accumulatedTextRef = useRef(''); // Hidden transcript for backend
  const isListeningRef = useRef(true);
  const availableVoicesRef = useRef([]);
  const selectedVoiceRef = useRef(null);

  const SILENCE_TIMEOUT = 2000;

  // Load available voices and select the best one
  useEffect(() => {
    const loadVoices = () => {
      const voices = synthesisRef.current.getVoices();
      availableVoicesRef.current = voices;

      if (voices.length > 0) {
        console.log('[Vosk] Available voices:', voices.map(v => `${v.name} (${v.lang})`));

        // Priority order for voice selection (best quality voices)
        const voicePriorities = [
          // Mac Premium voices (most natural)
          (v) => (v.name.includes('Samantha') || v.name.includes('Alex')) && v.lang.startsWith('en'),
          // Mac Enhanced voices
          (v) => v.name.includes('Enhanced') && v.lang.startsWith('en'),
          // Microsoft Natural voices (best quality, neural TTS)
          (v) => v.name.includes('Natural') && v.lang.startsWith('en'),
          // Microsoft Online voices (also good quality)
          (v) => v.name.includes('Online') && v.lang.startsWith('en'),
          // Google voices (high quality)
          (v) => v.name.includes('Google') && v.lang.startsWith('en'),
          // Microsoft Zira, David (standard Windows voices)
          (v) => (v.name.includes('Zira') || v.name.includes('David')) && v.lang.startsWith('en'),
          // Any English voice
          (v) => v.lang.startsWith('en'),
          // Fallback to first available
          () => true
        ];

        // Find the best voice
        for (const priority of voicePriorities) {
          const voice = voices.find(priority);
          if (voice) {
            selectedVoiceRef.current = voice;
            console.log('[Vosk] Selected voice:', voice.name, `(${voice.lang})`);
            break;
          }
        }
      }
    };

    // Load voices immediately
    loadVoices();

    // Some browsers require waiting for voiceschanged event
    synthesisRef.current.addEventListener('voiceschanged', loadVoices);

    return () => {
      synthesisRef.current.removeEventListener('voiceschanged', loadVoices);
    };
  }, []);

  // Initialize Vosk model
  useEffect(() => {
    const initVosk = async () => {
      try {
        console.log('[Vosk] Loading model from backend...');

        // Load model from our backend server (bypasses CORS issues)
        const model = await createModel('http://localhost:8000/api/vosk-model');
        modelRef.current = model;

        console.log('[Vosk] Model loaded successfully (offline voice recognition ready)');
      } catch (err) {
        console.error('[Vosk] Failed to load model:', err);
        alert('Failed to load voice recognition model. Please ensure the backend server is running.');
      }
    };

    initVosk();

    return () => {
      if (recognizerRef.current) {
        recognizerRef.current.remove();
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
    };
  }, []);

  // Start listening
  const startSession = useCallback(async () => {
    if (!modelRef.current) {
      alert('Voice recognition model is still loading. Please wait a moment and try again.');
      return;
    }

    if (inSession) return;

    console.log('[Vosk] Starting session');

    try {
      // Create recognizer from the model with sample rate
      const recognizer = new modelRef.current.KaldiRecognizer(16000);
      recognizerRef.current = recognizer;

      // Set up result handlers
      recognizer.on('result', (message) => {
        console.log('[Vosk] Result:', message);

        if (message.result && message.result.text) {
          const text = message.result.text;

          if (text.trim()) {
            console.log('[Vosk] Final text:', text);
            // Store in accumulated text
            accumulatedTextRef.current += ' ' + text;

            // Update live display
            setLiveTranscript(accumulatedTextRef.current);

            // Reset silence timer
            if (silenceTimeoutRef.current) {
              clearTimeout(silenceTimeoutRef.current);
            }

            // Detect silence
            silenceTimeoutRef.current = setTimeout(() => {
              console.log('[Vosk] Silence detected, processing...');
              if (accumulatedTextRef.current.trim()) {
                window.dispatchEvent(new CustomEvent('voiceSilenceDetected'));
              }
            }, SILENCE_TIMEOUT);
          }
        }
      });

      recognizer.on('partialresult', (message) => {
        if (message.result && message.result.partial) {
          const partial = message.result.partial;
          console.log('[Vosk] Partial:', partial);

          // Update live transcript display
          setLiveTranscript(accumulatedTextRef.current + ' ' + partial);

          // Allow interrupting AI speech
          if (isSpeaking && partial.trim()) {
            console.log('[Vosk] USER INTERRUPTION DETECTED - user can interrupt via button');
            // Don't auto-interrupt, let the user use the interrupt button
          }
        }
      });

      // Get microphone access
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      // Create audio context
      audioContextRef.current = new AudioContext({ sampleRate: 16000 });
      const source = audioContextRef.current.createMediaStreamSource(stream);
      const processor = audioContextRef.current.createScriptProcessor(4096, 1, 1);

      processor.onaudioprocess = (event) => {
        // Only process audio when actively listening
        if (recognizerRef.current && isListeningRef.current) {
          try {
            // Vosk acceptWaveform takes AudioBuffer directly
            recognizerRef.current.acceptWaveform(event.inputBuffer);
          } catch (error) {
            console.error('[Vosk] acceptWaveform failed:', error);
          }
        } else if (recognizerRef.current && !isListeningRef.current) {
          // Log when audio is being ignored (mic paused)
          // console.log('[Vosk] ⏸️ Microphone paused - ignoring audio');
        }
      };

      source.connect(processor);
      processor.connect(audioContextRef.current.destination);

      setInSession(true);
      setIsListening(true);
      isListeningRef.current = true;
      shouldRestartRef.current = true;
      accumulatedTextRef.current = '';

      console.log('[Vosk] Listening started');

    } catch (err) {
      console.error('[Vosk] Failed to start:', err);
      alert('Failed to access microphone. Please check permissions.');
    }
  }, [inSession, isSpeaking]);

  // End session
  const endSession = useCallback(() => {
    console.log('[Vosk] Ending session');

    shouldRestartRef.current = false;
    setInSession(false);
    setIsListening(false);

    if (silenceTimeoutRef.current) {
      clearTimeout(silenceTimeoutRef.current);
    }

    if (recognizerRef.current) {
      recognizerRef.current.remove();
      recognizerRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close();
      audioContextRef.current = null;
    }

    if (isSpeaking) {
      synthesisRef.current.cancel();
      setIsSpeaking(false);
    }

    accumulatedTextRef.current = '';
  }, [isSpeaking]);

  // Pause listening (for processing)
  const pauseListening = useCallback(() => {
    console.log('[Vosk] 🔴 PAUSING microphone (processing started)');
    isListeningRef.current = false;
    setIsListening(false);
    // Clear transcript buffer
    accumulatedTextRef.current = '';
    setLiveTranscript('');
  }, []);

  // Resume listening (after processing + TTS + delay)
  const resumeListening = useCallback(() => {
    if (shouldRestartRef.current && inSession) {
      console.log('[Vosk] 🟢 RESUMING microphone (ready to listen)');
      isListeningRef.current = true;
      setIsListening(true);
      // Clear buffer to ensure clean start
      accumulatedTextRef.current = '';
      setLiveTranscript('');
    }
  }, [inSession]);

  // Speak text
  const speak = useCallback(async (text) => {
    if (!text) {
      console.warn('[Vosk] speak() called with empty text');
      return;
    }

    console.log('[Vosk] Speaking:', text.substring(0, 50) + '...');
    console.log('[Vosk] Full text length:', text.length, 'characters');

    // Try ElevenLabs TTS first
    try {
      console.log('[Vosk] Attempting ElevenLabs TTS...');
      const token = localStorage.getItem('access_token');
      const response = await fetch('http://localhost:8000/api/tts', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ text })
      });

      if (response.ok) {
        console.log('[Vosk] ✅ Using ElevenLabs TTS');
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);

        setIsSpeaking(true);
        isListeningRef.current = false;
        setIsListening(false);

        audio.onended = () => {
          console.log('[Vosk] ✅ ElevenLabs TTS finished');
          setIsSpeaking(false);
          URL.revokeObjectURL(audioUrl);

          // Resume listening after delay
          console.log('[Vosk] Waiting 1.5 seconds before resuming listening...');
          setTimeout(() => {
            console.log('[Vosk] NOW resuming listening after speech...');
            if (inSession) {
              isListeningRef.current = true;
              setIsListening(true);
              console.log('[Vosk] 🟢 Microphone RESUMED and ready');
            }
          }, 1500);
        };

        audio.play();
        return; // Success - don't use fallback
      } else if (response.status !== 503) {
        console.warn('[Vosk] ElevenLabs TTS failed:', response.status);
      }
    } catch (err) {
      console.log('[Vosk] ElevenLabs not available, using browser TTS:', err.message);
    }

    // Fallback to browser TTS
    console.log('[Vosk] Using browser TTS fallback');

    // Cancel any ongoing speech
    synthesisRef.current.cancel();

    // Wait a moment for cancel to complete
    await new Promise(resolve => setTimeout(resolve, 50));

    const utterance = new SpeechSynthesisUtterance(text);

    // Use the best available voice
    if (selectedVoiceRef.current) {
      utterance.voice = selectedVoiceRef.current;
      console.log('[Vosk] Using voice:', selectedVoiceRef.current.name);
    }

    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    utterance.lang = 'en-US';

    let hasStarted = false;

    utterance.onstart = () => {
      console.log('[Vosk] ✅ Speech synthesis STARTED');
      hasStarted = true;
      setIsSpeaking(true);
      // Ensure microphone stays paused while AI speaks
      isListeningRef.current = false;
      setIsListening(false);
    };

    utterance.onend = () => {
      console.log('[Vosk] ✅ Speech synthesis ENDED');
      setIsSpeaking(false);

      // Clear any accumulated text that might have been captured
      accumulatedTextRef.current = '';
      setLiveTranscript('');

      // Add LONGER delay before resuming listening to prevent mic from picking up AI voice
      if (shouldRestartRef.current) {
        console.log('[Vosk] Waiting 1.5 seconds before resuming listening...');
        setTimeout(() => {
          console.log('[Vosk] NOW resuming listening after speech...');
          setIsListening(true);
          isListeningRef.current = true;
          // Clear again just to be safe
          accumulatedTextRef.current = '';
          setLiveTranscript('');
        }, 1500); // 1.5 second delay - plenty of time for AI voice to stop
      }
    };

    utterance.onerror = (event) => {
      console.error('[Vosk] ❌ Speech synthesis ERROR:', event.error);
      setIsSpeaking(false);

      // Clear accumulated text
      accumulatedTextRef.current = '';
      setLiveTranscript('');

      // Resume listening even on error (with delay)
      if (shouldRestartRef.current) {
        console.log('[Vosk] Waiting 1.5 seconds before resuming after error...');
        setTimeout(() => {
          console.log('[Vosk] NOW resuming listening after error...');
          setIsListening(true);
          isListeningRef.current = true;
          accumulatedTextRef.current = '';
          setLiveTranscript('');
        }, 1500);
      }
    };

    // Safety timeout: if speech doesn't start in 1 second, resume listening
    setTimeout(() => {
      if (!hasStarted) {
        console.warn('[Vosk] ⚠️ Speech synthesis did not start within 1 second - resuming listening');
        setIsSpeaking(false);
        if (shouldRestartRef.current) {
          // Add delay and clear transcript even in safety timeout
          setTimeout(() => {
            console.log('[Vosk] NOW resuming after safety timeout...');
            setIsListening(true);
            isListeningRef.current = true;
            accumulatedTextRef.current = '';
            setLiveTranscript('');
          }, 1500);
        }
      }
    }, 1000);

    console.log('[Vosk] Calling speechSynthesis.speak()...');
    synthesisRef.current.speak(utterance);

    // Verify speechSynthesis is working
    setTimeout(() => {
      console.log('[Vosk] Speech queue status:', {
        speaking: synthesisRef.current.speaking,
        pending: synthesisRef.current.pending,
        paused: synthesisRef.current.paused
      });
    }, 100);
  }, []);

  // Stop speaking (interrupt)
  const stopSpeaking = useCallback(() => {
    console.log('[Vosk] Stopping speech (interrupted by user)');
    synthesisRef.current.cancel();
    setIsSpeaking(false);

    // Clear accumulated text so we start fresh
    accumulatedTextRef.current = '';
    setLiveTranscript('');

    // Add LONGER delay before resuming listening to avoid picking up AI's last words
    setTimeout(() => {
      console.log('[Vosk] NOW resuming listening after interrupt delay...');
      setIsListening(true);
      isListeningRef.current = true;
      // Clear again to be safe
      accumulatedTextRef.current = '';
      setLiveTranscript('');
    }, 1500); // 1.5 second delay - same as TTS end
  }, []);

  // Get accumulated transcript (for backend only, not shown to user)
  const getTranscript = useCallback(() => {
    return accumulatedTextRef.current.trim();
  }, []);

  // Clear transcript
  const clearTranscript = useCallback(() => {
    accumulatedTextRef.current = '';
    setLiveTranscript('');

    if (silenceTimeoutRef.current) {
      clearTimeout(silenceTimeoutRef.current);
    }
  }, []);

  return {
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
  };
};
