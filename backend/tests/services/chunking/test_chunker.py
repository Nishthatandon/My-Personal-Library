import pytest

from my_personal_library.services.chunking.chunker import (
    ChunkingConfig,
    TextChunker,
)


def test_empty_text_returns_no_chunks():
    chunker = TextChunker()

    assert chunker.chunk("") == []
    assert chunker.chunk("   \n  ") == []


def test_short_text_returns_one_chunk():
    chunker = TextChunker()
    text = "This is a short document."

    chunks = chunker.chunk(text)

    assert len(chunks) == 1
    assert chunks[0].content == text
    assert chunks[0].chunk_index == 0
    assert chunks[0].start_char == 0
    assert chunks[0].end_char == len(text)


def test_long_text_is_split_into_multiple_chunks():
    config = ChunkingConfig(
        chunk_size=100,
        chunk_overlap=20,
    )
    chunker = TextChunker(config)

    text = ("This is a sentence about document processing. " * 20)

    chunks = chunker.chunk(text)

    assert len(chunks) > 1
    assert all(len(chunk.content) <= config.chunk_size for chunk in chunks)


def test_chunks_have_overlapping_content():
    config = ChunkingConfig(
        chunk_size=100,
        chunk_overlap=20,
    )
    chunker = TextChunker(config)

    text = " ".join(f"word{i}" for i in range(100))

    chunks = chunker.chunk(text)

    assert len(chunks) > 1

    first_end = chunks[0].end_char
    second_start = chunks[1].start_char

    assert second_start < first_end


def test_chunk_metadata_is_preserved():
    chunker = TextChunker()
    metadata = {"page_number": 3, "section": "Introduction"}

    chunks = chunker.chunk(
        "Some extracted document text.",
        metadata=metadata,
    )

    assert chunks[0].metadata == metadata


def test_chunk_indexes_are_sequential():
    config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
    chunker = TextChunker(config)

    text = "This is some document content. " * 30
    chunks = chunker.chunk(text)

    assert [chunk.chunk_index for chunk in chunks] == list(
        range(len(chunks))
    )


@pytest.mark.parametrize(
    "config",
    [
        {"chunk_size": 0, "chunk_overlap": 0},
        {"chunk_size": 100, "chunk_overlap": 100},
        {"chunk_size": 100, "chunk_overlap": -1},
        {"chunk_size": 100, "chunk_overlap": 10, "min_boundary_ratio": 1},
    ],
)
def test_invalid_chunking_configuration(config):
    with pytest.raises(ValueError):
        ChunkingConfig(**config)


def test_chunk_offsets_match_original_text():
    config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
    chunker = TextChunker(config)

    text = "This is a sentence about chunking. " * 20

    chunks = chunker.chunk(text)

    for chunk in chunks:
        extracted_text = text[chunk.start_char:chunk.end_char]

        assert extracted_text == chunk.content


def test_chunk_offsets_are_valid():
    config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
    chunker = TextChunker(config)

    text = "This is a sentence about chunking. " * 20

    chunks = chunker.chunk(text)

    for chunk in chunks:
        assert chunk.start_char >= 0
        assert chunk.end_char <= len(text)
        assert chunk.start_char < chunk.end_char
        assert len(chunk.content) <= config.chunk_size