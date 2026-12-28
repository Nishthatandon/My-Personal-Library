from my_personal_library.services.chunking.chunker import (
    ChunkingConfig,
    TextChunker,
)

text = """
Retrieval Augmented Generation combines information retrieval
with large language models.

The retrieval component searches a knowledge base for relevant
information. The language model then uses this information
to generate an answer.
""" * 10

chunker = TextChunker(
    ChunkingConfig(
        chunk_size=150,
        chunk_overlap=30,
    )
)

chunks = chunker.chunk(
    text,
    metadata={"source": "sample.txt"},
)

for chunk in chunks:
    print(f"\nChunk: {chunk.chunk_index}")
    print(f"Characters: {chunk.start_char}-{chunk.end_char}")
    print(chunk.content)
    print(chunk.metadata)