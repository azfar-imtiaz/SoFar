export default function BookCard({ book, onSelect }) {
  return (
    <div
      onClick={() => onSelect(book)}
      style={{
        cursor: 'pointer',
        border: '1px solid #ccc',
        borderRadius: '6px',
        padding: '12px',
        margin: '8px',
        width: '160px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '8px',
      }}
    >
      {book.thumbnail_url ? (
        <img src={book.thumbnail_url} alt={book.title} style={{ width: '100px', height: '140px', objectFit: 'cover' }} />
      ) : (
        <div style={{ width: '100px', height: '140px', background: '#eee', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px', color: '#999' }}>
          No cover
        </div>
      )}
      <div style={{ fontWeight: 'bold', fontSize: '13px', textAlign: 'center' }}>{book.title}</div>
      {book.author && <div style={{ fontSize: '12px', color: '#666', textAlign: 'center' }}>{book.author}</div>}
    </div>
  );
}
