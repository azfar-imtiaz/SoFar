import { useEffect, useState } from 'react';
import client from '../api/client';

export default function ChapterSelector({ book, onSelectChapter, onBack }) {
  const [chapterCount, setChapterCount] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    client.get(`/api/v1/books/${book.id}/status`)
      .then(res => setChapterCount(res.data.chapter_count))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [book.id]);

  if (loading) return <p>Loading chapters...</p>;
  if (error) return <p style={{ color: 'red' }}>Error: {error}</p>;
  if (!chapterCount) return (
    <div>
      <button onClick={onBack}>← Back</button>
      <p>No chapter data found for this book.</p>
    </div>
  );

  return (
    <div>
      <button onClick={onBack}>← Back</button>
      <h2>{book.title}</h2>
      <p>I've read up to Chapter...</p>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '12px' }}>
        {Array.from({ length: chapterCount }, (_, i) => i + 1).map(n => (
          <button
            key={n}
            onClick={() => onSelectChapter(n)}
            style={{ padding: '8px 14px', cursor: 'pointer' }}
          >
            Chapter {n}
          </button>
        ))}
      </div>
    </div>
  );
}
