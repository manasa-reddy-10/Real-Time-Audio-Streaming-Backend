
import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.auth.jwt import verify_clerk_jwt
from app.live.messages import (
    ErrorMessage,
    ReadyMessage,
    StartMessage,
    StopMessage,
    StoppedMessage,
)
from app.live.session import LiveSession


router = APIRouter()


@router.websocket("/live/transcribe")
async def live_transcribe(websocket: WebSocket) -> None:
    await websocket.accept()

    try:
        
        # Step 1: Wait for the first message (maximum 10 seconds).
        try:
            first_message = await asyncio.wait_for(
                websocket.receive(),
                timeout=10.0,
            )
        except asyncio.TimeoutError:
            error_message = ErrorMessage(
                code="start_timeout",
                detail="Start message was not received within 10 seconds.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return

        # Step 2: Check whether the first message is a valid start message.
        if first_message.get("type") == "websocket.disconnect":
            return

        # Binary audio is not allowed before the start message.
        if first_message.get("bytes") is not None:
            error_message = ErrorMessage(
                code="start_required",
                detail="A start message must be sent before audio.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return

        start_text = first_message.get("text")

        if start_text is None:
            error_message = ErrorMessage(
                code="invalid_start_message",
                detail="The first message must be a valid start message.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return

        try:
            start_data = json.loads(start_text)
            start_message = StartMessage.model_validate(start_data)
        except (json.JSONDecodeError, ValidationError):
            error_message = ErrorMessage(
                code="invalid_start_message",
                detail="The first message must be a valid start message.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return


        # Step 3: Accept only 16 kHz audio.
        if start_message.sample_rate != 16000:
            error_message = ErrorMessage(
                code="unsupported_sample_rate",
                detail="Only 16000 Hz audio is supported.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return

        # Step 4: Verify the user's authentication token.
        user = verify_clerk_jwt(start_message.token)

        if user is None:
            error_message = ErrorMessage(
                code="auth_failed",
                detail="Authentication failed. Invalid token.",
            )
            await websocket.send_json(error_message.model_dump())
            await websocket.close()
            return

        # Step 5: Create a session for the authenticated user.
        session = LiveSession(user_id=user["user_id"])

        # Step 6: Inform the client that the session is ready.
        ready_message = ReadyMessage(session_id=session.session_id)
        await websocket.send_json(ready_message.model_dump())

        # Step 7: Receive audio chunks and stop messages.
        while True:
            message = await websocket.receive()

            if message.get("type") == "websocket.disconnect":
                print(
                    f"Session {session.session_id} disconnected: "
                    f"chunks={session.chunk_count}, "
                    f"bytes={session.total_bytes}, "
                    f"duration={session.duration_seconds:.2f}s"
                )
                break

            # Handle binary audio messages.
            audio_chunk = message.get("bytes")

            if audio_chunk is not None:
                try:
                    session.add_audio_chunk(audio_chunk)
                except ValueError as error:
                    error_message = ErrorMessage(
                        code="invalid_audio_chunk",
                        detail=str(error),
                    )
                    await websocket.send_json(error_message.model_dump())
                    await websocket.close()
                    return

                if session.should_log_progress:
                    print(
                        f"Session {session.session_id}: "
                        f"chunks={session.chunk_count}, "
                        f"bytes={session.total_bytes}, "
                        f"duration={session.duration_seconds:.2f}s"
                    )

                continue

            # Handle text messages, including the stop message.
            text_message = message.get("text")

            if text_message is not None:
                try:
                    stop_data = json.loads(text_message)
                    StopMessage.model_validate(stop_data)
                except (json.JSONDecodeError, ValidationError):
                    error_message = ErrorMessage(
                        code="invalid_message",
                        detail="Expected a valid stop message.",
                    )
                    await websocket.send_json(error_message.model_dump())
                    await websocket.close()
                    return

                stopped_message = StoppedMessage()
                await websocket.send_json(stopped_message.model_dump())

                print(
                    f"Session {session.session_id} stopped: "
                    f"chunks={session.chunk_count}, "
                    f"bytes={session.total_bytes}, "
                    f"duration={session.duration_seconds:.2f}s"
                )

                await websocket.close()
                return

    except WebSocketDisconnect:
        pass

