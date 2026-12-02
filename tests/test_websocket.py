from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_websocket_connection_sends_welcome_message() -> None:
    with client.websocket_connect("/live/echo") as websocket:
        assert websocket.receive_json() == {
            "type": "connection",
            "status": "connected",
            "endpoint": "/live/echo",
        }


def test_text_message_is_echoed() -> None:
    with client.websocket_connect("/live/echo") as websocket:
        websocket.receive_json()
        websocket.send_text("hello")
        assert websocket.receive_json() == {"type": "text", "message": "hello"}


def test_binary_message_returns_byte_count() -> None:
    with client.websocket_connect("/live/echo") as websocket:
        websocket.receive_json()
        websocket.send_bytes(b"audio bytes")
        assert websocket.receive_json() == {"type": "binary", "byte_count": 11}


def test_multiple_messages_use_one_connection() -> None:
    with client.websocket_connect("/live/echo") as websocket:
        websocket.receive_json()
        websocket.send_text("first")
        websocket.send_bytes(b"1234")
        websocket.send_text("third")
        assert websocket.receive_json()["message"] == "first"
        assert websocket.receive_json()["byte_count"] == 4
        assert websocket.receive_json()["message"] == "third"


def test_client_disconnection_is_handled() -> None:
    with client.websocket_connect("/live/echo") as websocket:
        websocket.receive_json()


