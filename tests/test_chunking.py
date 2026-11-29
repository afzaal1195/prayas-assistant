import pytest

from app.chunking import chunk_words


def test_overlap_repeats_words_between_chunks():
    text = " ".join(f"w{i}" for i in range(20))
    chunks = chunk_words(text, size=8, overlap=3)
    first, second = chunks[0].split(), chunks[1].split()
    assert first[-3:] == second[:3]


def test_every_word_is_covered():
    text = " ".join(f"w{i}" for i in range(25))
    chunks = chunk_words(text, size=10, overlap=2)
    covered = set(" ".join(chunks).split())
    assert covered == set(text.split())


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_words("a b c", size=3, overlap=3)


from app.chunking import chunk_sentences

SENTENCES = (
    "Campus tours run Monday to Friday. Each day allows at most 40 visitors. "
    "Groups above 10 people need approval from the coordinator. "
    "Requests must be submitted 3 days in advance through the public form."
)


def test_sentence_chunks_never_split_a_sentence():
    chunks = chunk_sentences(SENTENCES, max_words=20)
    assert any("Requests must be submitted 3 days in advance through the public form." in c for c in chunks)
    for c in chunks:
        assert c.endswith(".")


def test_sentence_chunks_respect_max_words():
    for c in chunk_sentences(SENTENCES, max_words=20):
        assert len(c.split()) <= 20


def test_long_single_sentence_stays_whole():
    text = " ".join(["word"] * 50) + "."
    assert chunk_sentences(text, max_words=10) == [text]


from app.chunking import chunk_sections, split_sections

SECTIONED = "# Alpha\nOne two three. Four five six.\n\n# Beta\nSeven eight nine."


def test_split_sections_reads_titles_and_bodies():
    assert split_sections(SECTIONED) == [("Alpha", "One two three. Four five six."), ("Beta", "Seven eight nine.")]


def test_titles_are_prefixed_only_when_asked():
    plain = chunk_sections(SECTIONED, max_words=20, with_title=False)
    titled = chunk_sections(SECTIONED, max_words=20, with_title=True)
    assert plain == ["One two three. Four five six.", "Seven eight nine."]
    assert titled == ["Alpha: One two three. Four five six.", "Beta: Seven eight nine."]


def test_section_chunks_never_cross_sections():
    for c in chunk_sections(SECTIONED, max_words=100):
        assert not ("six." in c and "Seven" in c)


from app.chunking import chunk_document, has_headings


def test_chunk_document_uses_titles_when_headings_exist():
    chunks = chunk_document(SECTIONED, max_words=20)
    assert chunks == ["Alpha: One two three. Four five six.", "Beta: Seven eight nine."]


def test_chunk_document_falls_back_to_plain_sentences():
    text = "One two three. Four five six."
    assert not has_headings(text)
    assert chunk_document(text, max_words=20) == chunk_sentences(text, max_words=20)
