/**
 * useWhisperVoice Hook
 * Handles speech recognition using OpenAI Whisper API (much more accurate than Vosk)
 * Records audio and sends to backend for transcription
 */
import { useState, useRef, useCallback, useEffect } from 'react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function useWhisperVoice() {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [inSession, setInSession] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState('');

  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const silenceTimerRef = useRef(null);
  const synthesisRef = useRef(window.speechSynthesis);
  const selectedVoiceRef = useRef(null);
  const isListeningRef = useRef(false);
  const recognitionRef = useRef(null);  // Browser speech recognition for live preview

  // Load best available voice
  useEffect(() => {
    const loadVoices = () => {
      const voices = synthesisRef.current.getVoices();
      if (voices.length > 0) {
        const voicePriorities = [
          (v) => (v.name.includes('Samantha') || v.name.includes('Alex')) && v.lang.startsWith('en'),
          (v) => v.name.includes('Enhanced') && v.lang.startsWith('en'),
          (v) => v.name.includes('Google') && v.lang.startsWith('en'),
          (v) => v.lang.startsWith('en'),
          () => true
        ];
        for (const priority of voicePriorities) {
          const voice = voices.find(priority);
          if (voice) {
            selectedVoiceRef.current = voice;
            console.log('[Whisper] Selected voice:', voice.name);
            break;
          }
        }
      }
    };
    loadVoices();
    synthesisRef.current.addEventListener('voiceschanged', loadVoices);
    return () => synthesisRef.current.removeEventListener('voiceschanged', loadVoices);
  }, []);

  // Stop recording and transcribe
  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
      setIsListening(false);
      isListeningRef.current = false;
      setLiveTranscript('Processing...');
      console.log('[Whisper] Stopped recording');
    }

    // Stop browser recognition for live preview
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
        recognitionRef.current = null;
        console.log('[Whisper] Stopped browser recognition');
      } catch (e) {
        // Ignore errors if already stopped
      }
    }
  }, []);

  // Reset silence timer
  const resetSilenceTimer = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
    }
    silenceTimerRef.current = setTimeout(() => {
      if (isListeningRef.current) {
        console.log('[Whisper] Silence detected after 20 seconds, auto-processing...');
        stopRecording();
      }
    }, 20000); // 20 seconds of silence
  }, [stopRecording]);

  // Start recording session
  const startSession = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Start MediaRecorder for Whisper transcription
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm'
      });

      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        audioChunksRef.current = [];

        // Send to Whisper API for transcription
        if (audioBlob.size > 1000) { // Only if we have meaningful audio
          await transcribeAudio(audioBlob);
        }
      };

      mediaRecorder.start();
      setIsListening(true);
      isListeningRef.current = true;
      setInSession(true);

      // Start browser speech recognition for live preview
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRecognition) {
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onresult = (event) => {
          let interimTranscript = '';
          let finalTranscript = '';

          for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalTranscript += transcript + ' ';
            } else {
              interimTranscript += transcript;
            }
          }

          // Show live transcript (prefer interim for real-time feel)
          const currentTranscript = (finalTranscript + interimTranscript).trim();
          if (currentTranscript) {
            setLiveTranscript(currentTranscript);
          }
        };

        recognition.onerror = (event) => {
          console.log('[Whisper] Browser recognition error:', event.error);
        };

        recognition.start();
        recognitionRef.current = recognition;
        console.log('[Whisper] Browser recognition started for live preview');
      } else {
        setLiveTranscript('Listening...');
      }

      console.log('[Whisper] Session started');

      // Start silence detection (20 seconds timeout for long speech)
      resetSilenceTimer();

    } catch (error) {
      console.error('[Whisper] Error starting session:', error);
    }
  }, [resetSilenceTimer]);

  // End session
  const endSession = useCallback(() => {
    stopRecording();
    setInSession(false);
    setLiveTranscript('');
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
    }

    // Stop browser recognition if still running
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
        recognitionRef.current = null;
      } catch (e) {
        // Ignore errors if already stopped
      }
    }

    console.log('[Whisper] Session ended');
  }, [stopRecording]);

  // Transcribe audio using Whisper API
  const transcribeAudio = async (audioBlob) => {
    try {
      const formData = new FormData();
      formData.append('audio', audioBlob, 'audio.webm');

      const token = localStorage.getItem('access_token');
      const response = await fetch(`${API_URL}/api/whisper/transcribe`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        },
        body: formData
      });

      if (response.ok) {
        const data = await response.json();
        setLiveTranscript(data.text);
        console.log('[Whisper] Transcription:', data.text);

        // Dispatch event for Chat component to handle
        window.dispatchEvent(new CustomEvent('whisperTranscriptionComplete', {
          detail: { text: data.text }
        }));

        return data.text;
      } else {
        console.error('[Whisper] Transcription failed:', response.status);
        setLiveTranscript('');
      }
    } catch (error) {
      console.error('[Whisper] Transcription error:', error);
      setLiveTranscript('');
    }
  };

  // Speak text (same as before, using browser TTS or ElevenLabs)
  const speak = useCallback(async (text) => {
    if (!text) return;

    // Stop recording before speaking to avoid feedback loop
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
      setIsListening(false);
      isListeningRef.current = false;
      // Clear audio chunks without processing
      audioChunksRef.current = [];
      console.log('[Whisper] Stopped recording before speaking');
    }

    // Stop browser recognition before speaking
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
        recognitionRef.current = null;
        console.log('[Whisper] Stopped browser recognition before speaking');
      } catch (e) {
        // Ignore errors if already stopped
      }
    }

    // Clear any pending silence timer
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
    }

    // Try ElevenLabs first
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(`${API_URL}/api/tts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ text })
      });

      if (response.ok) {
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);

        setIsSpeaking(true);
        audio.onended = () => {
          setIsSpeaking(false);
          URL.revokeObjectURL(audioUrl);
          setLiveTranscript(''); // Clear transcript
          setTimeout(() => {
            if (inSession) {
              startSession(); // Resume listening
            }
          }, 1500);
        };
        audio.play();
        return;
      }
    } catch (err) {
      console.log('[Whisper] ElevenLabs not available, using browser TTS');
    }

    // Fallback to browser TTS
    synthesisRef.current.cancel();
    await new Promise(resolve => setTimeout(resolve, 50));

    const utterance = new SpeechSynthesisUtterance(text);
    if (selectedVoiceRef.current) {
      utterance.voice = selectedVoiceRef.current;
    }
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => {
      setIsSpeaking(false);
      setLiveTranscript(''); // Clear transcript
      setTimeout(() => {
        if (inSession) {
          startSession(); // Resume listening
        }
      }, 1500);
    };

    synthesisRef.current.speak(utterance);
  }, [inSession, startSession]);

  const stopSpeaking = useCallback(() => {
    synthesisRef.current.cancel();
    setIsSpeaking(false);
  }, []);

  const getTranscript = useCallback(() => liveTranscript, [liveTranscript]);
  const clearTranscript = useCallback(() => setLiveTranscript(''), []);
  const pauseListening = useCallback(() => {
    setIsListening(false);
    isListeningRef.current = false;
  }, []);
  const resumeListening = useCallback(() => {
    setIsListening(true);
    isListeningRef.current = true;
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
    stopRecording, // Expose for manual processing
  };
}
