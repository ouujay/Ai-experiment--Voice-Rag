import { useState, useEffect } from 'react';
import styles from './VoiceOrb.module.css';

/**
 * VoiceOrb - Beautiful voice animation component with continuous conversation mode
 *
 * States:
 * - 'idle': Static orb, no animation - Click to start session
 * - 'session': Active session with gentle pulsing - waiting for user or AI
 * - 'listening': User is speaking (ripples + intense glow)
 * - 'speaking': AI is responding (breathing + ripples)
 * - 'processing': Spinning effect while processing
 *
 * Props:
 * @param {string} state - Current state ('idle', 'session', 'listening', 'speaking', 'processing')
 * @param {Function} onClick - Click handler for the orb (starts session when idle)
 * @param {Function} onEndSession - Called when user clicks X to end session
 * @param {boolean} inSession - Whether a voice session is active
 */
export default function VoiceOrb({ state = 'idle', onClick, onEndSession, inSession = false }) {
  const [displayState, setDisplayState] = useState(state);

  useEffect(() => {
    setDisplayState(state);
  }, [state]);

  const getOrbClassName = () => {
    const classes = [styles.orb];

    if (displayState === 'idle') {
      classes.push(styles.idle);
    } else if (displayState === 'session') {
      classes.push(styles.session);
    } else if (displayState === 'listening') {
      classes.push(styles.listening);
    } else if (displayState === 'speaking') {
      classes.push(styles.speaking);
    } else if (displayState === 'processing') {
      classes.push(styles.processing);
    }

    return classes.join(' ');
  };

  const getStatusText = () => {
    switch (displayState) {
      case 'idle':
        return 'Click to start';
      case 'session':
        return 'Session active';
      case 'listening':
        return 'Listening...';
      case 'speaking':
        return 'Speaking...';
      case 'processing':
        return 'Processing...';
      default:
        return 'Click to start';
    }
  };

  return (
    <div className={styles.orbWrapper}>
      <div className={styles.orbContainer}>
        {/* Close button - only show during active session */}
        {inSession && (
          <button
            className={styles.closeButton}
            onClick={onEndSession}
            aria-label="End session"
            title="End voice session"
          >
            ×
          </button>
        )}

        <div className={getOrbClassName()} onClick={onClick}>
          {/* Ripple effects for speaking/listening states */}
          <div className={styles.ripple}></div>
          <div className={styles.ripple}></div>
          <div className={styles.ripple}></div>
          <div className={styles.ripple}></div>

          {/* Inner glow effect */}
          <div className={styles.innerGlow}></div>

          {/* Energy particles for active states */}
          <div className={styles.particle}></div>
          <div className={styles.particle}></div>
          <div className={styles.particle}></div>
          <div className={styles.particle}></div>
        </div>
      </div>

      <div className={`${styles.status} ${displayState !== 'idle' ? styles.active : ''}`}>
        {getStatusText()}
      </div>
    </div>
  );
}
