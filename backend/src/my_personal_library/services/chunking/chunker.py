
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChunkingConfig:
    chunk_size: int = 3000
    chunk_overlap: int = 300
    min_boundary_ratio: float = 0.70

    def __post_init__(self) -> None:
        if self.chunk_size <= 0:
            raise ValueError("Chunk size must be positive.")

        if self.chunk_overlap < 0:
            raise ValueError("Chunk overlap cannot be negative.")

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Chunk overlap must be smaller than chunk size.")

        if not 0 < self.min_boundary_ratio < 1:
            raise ValueError("Boundary ratio must be between 0 and 1.")


@dataclass(frozen=True)
class TextChunk:
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    metadata: dict = field(default_factory=dict)


class TextChunker:
    def __init__(self, config: ChunkingConfig | None = None) -> None:
        self.config = config or ChunkingConfig()

    def _find_boundary(self, text: str, start: int, end: int) -> int:
        """
        Find a natural boundary near the end of the target chunk.
        Falls back to a hard character boundary if necessary.
        """
        minimum = start + int(
            self.config.chunk_size * self.config.min_boundary_ratio
        )

        separators = ["\n\n", "\n", ". ", "? ", "! ", " "]

        for separator in separators:
            boundary = text.rfind(separator, minimum, end)

            if boundary != -1:
                return boundary + len(separator)

        return end

    def chunk(
        self,
        text: str,
        metadata: dict | None = None,
    ) -> list[TextChunk]:
        if not text or not text.strip():
            return []

        metadata = metadata or {}
        chunks: list[TextChunk] = []

        text_length = len(text)
        start = 0
        chunk_index = 0

        while start < text_length:
            target_end = min(
                start + self.config.chunk_size,
                text_length,
            )

            if target_end == text_length:
                end = text_length
            else:
                end = self._find_boundary(text, start, target_end)

            raw_content = text[start:end]

            # Calculate offsets after trimming surrounding whitespace.
            leading_whitespace = len(raw_content) - len(
                raw_content.lstrip()
            )
            content = raw_content.strip()

            actual_start = start + leading_whitespace
            actual_end = actual_start + len(content)

            if content:
                chunks.append(
                    TextChunk(
                        content=content,
                        chunk_index=chunk_index,
                        start_char=actual_start,
                        end_char=actual_end,
                        metadata=metadata.copy(),
                    )
                )
                chunk_index += 1

            if end >= text_length:
                break

            # Move forward while retaining the configured overlap.
            next_start = max(
                start + 1,
                end - self.config.chunk_overlap,
            )

            start = next_start

        return chunks
