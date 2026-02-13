import { useState } from 'react';

interface Props {
  messageId: string;
}

export function FeedbackButtons({ messageId }: Props) {
  const [submitted, setSubmitted] = useState<string | null>(null);

  const submitFeedback = async (quality: string) => {
    setSubmitted(quality);
    try {
      await fetch('http://localhost:8000/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message_id: messageId, quality }),
      });
    } catch {
      // Non-critical
    }
  };

  if (submitted) {
    return (
      <div className="feedback-buttons">
        <span className="feedback-thanks">
          {submitted === 'good' ? 'Thanks!' : 'Noted, will improve'}
        </span>
      </div>
    );
  }

  return (
    <div className="feedback-buttons">
      <button className="feedback-btn good" onClick={() => submitFeedback('good')} title="Good response">
        +
      </button>
      <button className="feedback-btn bad" onClick={() => submitFeedback('bad')} title="Needs improvement">
        -
      </button>
    </div>
  );
}
