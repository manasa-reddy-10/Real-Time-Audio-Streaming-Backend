
import pytest

from app.live.session import (
    BYTES_PER_SECOND,
    MAX_CHUNK_SIZE,
    LiveSession,
)


def test_session_gets_unique_ids() -> None:
    session1 = LiveSession(user_id="user-1")
    session2 = LiveSession(user_id="user-1")

    assert session1.session_id != session2.session_id


def test_session_starts_with_zero_counters() -> None:
    session = LiveSession(user_id="user-1")

    assert session.total_bytes == 0
    assert session.chunk_count == 0
    assert session.duration_seconds == 0.0


def test_add_audio_chunk_updates_counters() -> None:
    session = LiveSession(user_id="user-1")

    audio_chunk = b"\x00" * 8000
    session.add_audio_chunk(audio_chunk)

    assert session.total_bytes == 8000
    assert session.chunk_count == 1


def test_multiple_chunks_are_counted() -> None:
    session = LiveSession(user_id="user-1")

    session.add_audio_chunk(b"\x00" * 8000)
    session.add_audio_chunk(b"\x00" * 8000)

    assert session.total_bytes == 16000
    assert session.chunk_count == 2


def test_duration_is_calculated_correctly() -> None:
    session = LiveSession(user_id="user-1")

    session.add_audio_chunk(b"\x00" * BYTES_PER_SECOND)

    assert session.duration_seconds == 1.0


def test_empty_audio_chunk_is_rejected() -> None:
    session = LiveSession(user_id="user-1")

    with pytest.raises(ValueError, match="cannot be empty"):
        session.add_audio_chunk(b"")


def test_chunk_larger_than_one_second_is_rejected() -> None:
    session = LiveSession(user_id="user-1")

    oversized_chunk = b"\x00" * (MAX_CHUNK_SIZE + 1)

    with pytest.raises(ValueError, match="cannot exceed 1 second"):
        session.add_audio_chunk(oversized_chunk)


def test_non_bytes_audio_chunk_is_rejected() -> None:
    session = LiveSession(user_id="user-1")

    with pytest.raises(TypeError, match="must be bytes"):
        session.add_audio_chunk("audio data")  # type: ignore[arg-type]


def test_progress_is_not_logged_before_one_second() -> None:
    session = LiveSession(user_id="user-1")

    assert session.should_log_progress is False

    # Each chunk represents 0.25 seconds.
    session.add_audio_chunk(b"\x00" * 8000)
    session.add_audio_chunk(b"\x00" * 8000)
    session.add_audio_chunk(b"\x00" * 8000)

    assert session.duration_seconds == 0.75
    assert session.should_log_progress is False


def test_progress_is_logged_once_per_completed_second() -> None:
    session = LiveSession(user_id="user-1")

    # Four 0.25-second chunks make one full second.
    for _ in range(4):
        session.add_audio_chunk(b"\x00" * 8000)

    assert session.duration_seconds == 1.0
    assert session.should_log_progress is True
    assert session.logged_seconds == 1

    # Another 0.25 seconds should not trigger another log.
    session.add_audio_chunk(b"\x00" * 8000)

    assert session.should_log_progress is False

    # Add three more chunks to reach two full seconds.
    for _ in range(3):
        session.add_audio_chunk(b"\x00" * 8000)

    assert session.duration_seconds == 2.0
    assert session.should_log_progress is True
    assert session.logged_seconds == 2


def test_session_accepts_audio_up_to_maximum_duration() -> None:
    session = LiveSession(user_id="user-1")

    # Simulate a session that already contains 599 seconds.
    session.total_bytes = BYTES_PER_SECOND * 599

    # One more second brings the session to exactly 600 seconds.
    session.add_audio_chunk(b"\x00" * BYTES_PER_SECOND)

    assert session.duration_seconds == 600
    assert session.chunk_count == 1


def test_session_rejects_audio_beyond_maximum_duration() -> None:
    session = LiveSession(user_id="user-1")

    # Simulate a session that already contains 599.5 seconds.
    session.total_bytes = BYTES_PER_SECOND * 599 + 16000

    # Another 0.75 seconds would exceed 600 seconds.
    with pytest.raises(ValueError, match="Maximum session duration"):
        session.add_audio_chunk(b"\x00" * 24000)

    # Rejected audio must not change the session counters.
    assert session.duration_seconds == 599.5
    assert session.chunk_count == 0

