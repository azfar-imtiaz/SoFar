import { useState } from 'react';

export default function QueryInterface({ book, chapter, onBack }) {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const apiUrl = import.meta.env.VITE_API_URL;

  async function handleSubmit(e) {
    e.preventDefault();
    setAnswer('');
    setError(null);
    setLoading(true);

    try {
      const response = await fetch(`${apiUrl}/api/v1/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id: book.id, up_to_chapter: chapter, question }),
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(`${response.status}: ${text}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let result = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        result += decoder.decode(value, { stream: true });
        setAnswer(result);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: '700px', margin: '0 auto', padding: '16px' }}>
      <button onClick={onBack}>← Back</button>
      <h2>{book.title}</h2>
      <p style={{ color: '#666' }}>Reading up to Chapter {chapter}</p>
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '8px', marginTop: '16px' }}>
        <input
          value={question}
          onChange={e => setQuestion(e.target.value)}
          placeholder="Ask a question about the book..."
          disabled={loading}
          style={{ flex: 1, padding: '8px', fontSize: '14px' }}
        />
        <button type="submit" disabled={loading || !question.trim()} style={{ padding: '8px 16px' }}>
          {loading ? 'Thinking...' : 'Ask'}
        </button>
      </form>
      {error && <p style={{ color: 'red', marginTop: '12px' }}>Error: {error}</p>}
      {answer && (
        <div style={{ marginTop: '20px', lineHeight: '1.6' }}>
          <h3>Answer</h3>
          <p style={{ whiteSpace: 'pre-wrap' }}>{answer}</p>
        </div>
      )}
    </div>
  );
}
