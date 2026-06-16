import { useState } from 'react';
import BookList from './components/BookList';
import ChapterSelector from './components/ChapterSelector';
import QueryInterface from './components/QueryInterface';

export default function App() {
  const [selectedBook, setSelectedBook] = useState(null);
  const [selectedChapter, setSelectedChapter] = useState(null);

  if (selectedBook && selectedChapter !== null) {
    return (
      <QueryInterface
        book={selectedBook}
        chapter={selectedChapter}
        onBack={() => setSelectedChapter(null)}
      />
    );
  }

  if (selectedBook) {
    return (
      <ChapterSelector
        book={selectedBook}
        onSelectChapter={setSelectedChapter}
        onBack={() => setSelectedBook(null)}
      />
    );
  }

  return <BookList onSelectBook={setSelectedBook} />;
}
