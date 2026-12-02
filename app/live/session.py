
from dataclasses import dataclass, field
from uuid import uuid4


SAMPLE_RATE = 16000
CHANNELS = 1
BYTES_PER_SAMPLE = 2

BYTES_PER_SECOND = SAMPLE_RATE * CHANNELS * BYTES_PER_SAMPLE
MAX_CHUNK_SIZE = BYTES_PER_SECOND
MAX_SESSION_DURATION_SECONDS = 600


@dataclass
class LiveSession:
    user_id: str
    session_id: str = field(default_factory=lambda: str(uuid4()))
    total_bytes: int = 0
    chunk_count: int = 0
    logged_seconds: int = 0

    def add_audio_chunk(self, audio_chunk: bytes) -> None:
        if not isinstance(audio_chunk, bytes):
            raise TypeError("Audio chunk must be bytes.")

        if len(audio_chunk) == 0:
            raise ValueError("Audio chunk cannot be empty.")

        if len(audio_chunk) > MAX_CHUNK_SIZE:
            raise ValueError("Audio chunk cannot exceed 1 second.")

        # Calculate the total size after adding this new chunk.
        new_total_bytes = self.total_bytes + len(audio_chunk)

        # Convert the total bytes into audio duration.
        new_duration = new_total_bytes / BYTES_PER_SECOND

        # Reject the chunk if the session exceeds 10 minutes.
        if new_duration > MAX_SESSION_DURATION_SECONDS:
            raise ValueError(
                "Maximum session duration of 600 seconds exceeded."
            )

        # Update counters only after all validations pass.
        self.total_bytes += len(audio_chunk)
        self.chunk_count += 1

    @property
    def duration_seconds(self) -> float:
        return self.total_bytes / BYTES_PER_SECOND

    @property
    def should_log_progress(self) -> bool:
        completed_seconds = int(self.duration_seconds)

        if completed_seconds > self.logged_seconds:
            self.logged_seconds = completed_seconds
            return True

        return False
def test_session_accepts_audio_up_to_maximum_duration() -> None:
    from app.live.session import (
        BYTES_PER_SECOND,
        MAX_SESSION_DURATION_SECONDS,
        LiveSession,
    )

    session = LiveSession(user_id="user-1")

    # Add exactly 600 seconds of audio.
    session.add_audio_chunk(
        b"\x00" * (BYTES_PER_SECOND * MAX_SESSION_DURATION_SECONDS)
    )

    assert session.duration_seconds == 600
    assert session.total_bytes == 19_200_000


def test_session_rejects_audio_beyond_maximum_duration() -> None:
    import pytest

    from app.live.session import BYTES_PER_SECOND, LiveSession

    session = LiveSession(user_id="user-1")

    # First, add 599 seconds of audio.
    session.add_audio_chunk(b"\x00" * (BYTES_PER_SECOND * 599))

    # Then try to add another 2 seconds.
    with pytest.raises(
        ValueError,
        match="Maximum session duration of 600 seconds exceeded.",
    ):
        session.add_audio_chunk(b"\x00" * (BYTES_PER_SECOND * 2))

    # The rejected chunk must not change the session counters.
    assert session.duration_seconds == 599
    assert session.chunk_count == 1
