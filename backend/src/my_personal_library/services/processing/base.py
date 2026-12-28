from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ParsedContent:
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


class DocumentParsingError(Exception):
    """Raised when a document cannot be parsed."""


class BaseParser(ABC):

    @abstractmethod
    def parse(self, file_path: Path) -> list[ParsedContent]:
        """
        Extract content from a document.

        Returns a list of ParsedContent objects.
        """
        raise NotImplementedError