from abc import ABC, abstractmethod
from pathlib import Path


class TTSEngine(ABC):
    """Abstract text-to-speech engine.

    Swap implementations (Piper, Coqui, XTTS) without
    changing NarrationService business logic.
    """

    @abstractmethod
    def synthesize(
            self,
            text: str,
            output_path: Path
    ) -> float:
        """Synthesize text to an audio file.

        Returns:
            Audio duration in seconds.
        """

        raise NotImplementedError
