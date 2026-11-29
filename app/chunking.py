import re


def chunk_words(text: str, size: int = 12, overlap: int = 4) -> list[str]:
    """Split text into word chunks of `size`, repeating `overlap` words between neighbours."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = text.split()
    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        piece = words[start:start + size]
        if len(piece) > overlap or start == 0:
            chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def chunk_sentences(text: str, max_words: int = 20, overlap_sentences: int = 0) -> list[str]:
    """Group whole sentences into chunks of at most `max_words` words (a lone long sentence stays whole)."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    chunks: list[str] = []
    i = 0
    while i < len(sentences):
        j, count = i, 0
        while j < len(sentences):
            n = len(sentences[j].split())
            if j > i and count + n > max_words:
                break
            count += n
            j += 1
        chunks.append(" ".join(sentences[i:j]))
        if j >= len(sentences):
            break
        i = max(j - overlap_sentences, i + 1)
    return chunks


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split text on lines starting with '# ' into (title, body) pairs. Text without headings is one untitled section."""
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        if line.startswith("# "):
            sections.append((line[2:].strip(), []))
        elif line.strip():
            sections[-1][1].append(line.strip())
    return [(title, " ".join(body)) for title, body in sections if body]


def chunk_sections(text: str, max_words: int = 20, with_title: bool = False) -> list[str]:
    """Sentence chunks that never cross a section boundary; optionally prefixed with 'Title: '."""
    chunks = []
    for title, body in split_sections(text):
        for chunk in chunk_sentences(body, max_words=max_words):
            chunks.append(f"{title}: {chunk}" if with_title and title else chunk)
    return chunks


def has_headings(text: str) -> bool:
    return any(line.startswith("# ") for line in text.splitlines())


def chunk_document(text: str, max_words: int = 40) -> list[str]:
    """Titled section chunks when the text has '# ' headings, plain sentence chunks otherwise."""
    if has_headings(text):
        return chunk_sections(text, max_words=max_words, with_title=True)
    return chunk_sentences(text, max_words=max_words)
