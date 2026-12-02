from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


client = TestClient(app)


def test_start_message_receives_ready_response() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        response = websocket.receive_json()

        assert response["type"] == "ready"
        assert isinstance(response["session_id"], str)
        assert len(response["session_id"]) > 0


def test_each_connection_gets_a_unique_session_id() -> None:
    session_ids = []

    for _ in range(2):
        with client.websocket_connect("/live/transcribe") as websocket:
            websocket.send_json({
                "type": "start",
                "token": "valid-test-token",
                "sample_rate": 16000,
            })

            response = websocket.receive_json()
            session_ids.append(response["session_id"])

    assert session_ids[0] != session_ids[1]


def test_invalid_token_receives_auth_failed() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "wrong-token",
            "sample_rate": 16000,
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "auth_failed"

        try:
            websocket.receive_json()
            assert False, "Expected the server to close the connection."
        except WebSocketDisconnect:
            pass


def test_wrong_message_type_receives_error() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "stop",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "invalid_start_message"


def test_missing_required_field_receives_error() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "sample_rate": 16000,
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "invalid_start_message"


def test_unsupported_sample_rate_receives_error() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 44100,
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "unsupported_sample_rate"


def test_no_start_message_receives_timeout_error() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "start_timeout"
        assert "10 seconds" in response["detail"]

def test_oversized_audio_chunk_is_rejected() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        ready_response = websocket.receive_json()
        assert ready_response["type"] == "ready"

        oversized_chunk = b"\x00" * 32001
        websocket.send_bytes(oversized_chunk)

        error_response = websocket.receive_json()

        assert error_response["type"] == "error"
        assert error_response["code"] == "invalid_audio_chunk"
        assert "cannot exceed 1 second" in error_response["detail"]

        try:
            websocket.receive_json()
            assert False, "Expected the server to close the connection."
        except WebSocketDisconnect:
            pass

def test_stop_message_receives_stopped_response() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        ready_response = websocket.receive_json()
        assert ready_response["type"] == "ready"

        websocket.send_json({"type": "stop"})

        stopped_response = websocket.receive_json()

        assert stopped_response == {"type": "stopped"}

        try:
            websocket.receive_json()
            assert False, "Expected the server to close the connection."
        except WebSocketDisconnect:
            pass


def test_invalid_text_message_receives_error() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        ready_response = websocket.receive_json()
        assert ready_response["type"] == "ready"

        websocket.send_json({})

        error_response = websocket.receive_json()

        assert error_response["type"] == "error"
        assert error_response["code"] == "invalid_message"

        try:
            websocket.receive_json()
            assert False, "Expected the server to close the connection."
        except WebSocketDisconnect:
            pass

def test_audio_chunks_are_counted_before_stop(capsys) -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_json({
            "type": "start",
            "token": "valid-test-token",
            "sample_rate": 16000,
        })

        ready_response = websocket.receive_json()
        assert ready_response["type"] == "ready"

        # Send two audio chunks, each containing 8,000 bytes.
        websocket.send_bytes(b"\x00" * 8000)
        websocket.send_bytes(b"\x00" * 8000)

        # Tell the server that audio transmission is complete.
        websocket.send_json({"type": "stop"})

        stopped_response = websocket.receive_json()
        assert stopped_response == {"type": "stopped"}

    # Check the final session summary printed by the backend.
    captured = capsys.readouterr()

    assert "chunks=2" in captured.out
    assert "bytes=16000" in captured.out
    assert "duration=0.50s" in captured.out

def test_audio_before_start_receives_start_required() -> None:
    with client.websocket_connect("/live/transcribe") as websocket:
        websocket.send_bytes(b"\x00" * 8000)

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["code"] == "start_required"

        try:
            websocket.receive_json()
            assert False, "Expected the server to close the connection."
        except WebSocketDisconnect:
            pass
    
