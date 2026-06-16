import { useEffect, useState } from 'react';
import client from '../api/client';
import BookCard from './BookCard';

export default function BookList({ onSelectBook }) {
  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    client.get('/api/v1/books/vectorized')
      .then(res => setBooks(res.data))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading books...</p>;
  if (error) return <p style={{ color: 'red' }}>Error: {error}</p>;
  if (!books.length) return <p>No vectorized books available yet.</p>;

  return (
    <div>
      <h2>Select a Book</h2>
      <div style={{ display: 'flex', flexWrap: 'wrap' }}>
        {books.map(book => (
          <BookCard key={book.id} book={book} onSelect={onSelectBook} />
        ))}
      </div>
    </div>
  );
}
