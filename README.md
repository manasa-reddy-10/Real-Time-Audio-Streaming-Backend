# LT-05 Live Audio WebSocket Backend

A FastAPI practice backend for the live-audio transport stage of a meeting transcription pipeline. It validates a session start message, performs mock authentication, receives binary PCM audio chunks, tracks session statistics, enforces limits, and handles stop and disconnect flows.

This repository documents the actual LT-05 implementation. It does not perform speech recognition, partial transcription, final transcription, or speaker diarization.

## Architecture

```text
WebSocket client
  -> /live/transcribe
      -> start validation
      -> mock JWT verification
      -> LiveSession creation
      -> binary PCM chunk validation/counting
      -> stop response and close
```

The application also registers the inherited LT-01 `/live/echo` foundation route because it is part of the actual local application.

## Implemented functionality

- Requires a JSON `start` message before audio.
- Requires the mock token `valid-test-token`.
- Requires 16 kHz audio.
- Receives binary PCM audio chunks.
- Tracks session ID, user ID, bytes, chunks, and duration.
- Rejects empty chunks, chunks larger than 32,000 bytes, and sessions over 600 seconds.
- Returns structured JSON errors.
- Handles valid stop messages and unexpected disconnects.
- Includes a Python WebSocket client and test-audio generator.

## Audio contract

The endpoint expects mono, 16 kHz, 16-bit PCM audio. At this format, 32,000 bytes represent one second. The endpoint accepts chunks up to 32,000 bytes and limits a session to 600 seconds.

## Protocol

Start:

```json
{"type":"start","token":"valid-test-token","sample_rate":16000}
```

Ready:

```json
{"type":"ready","session_id":"generated-session-id"}
```

Binary messages contain raw PCM bytes. The backend counts them but does not transcribe them.

Stop:

```json
{"type":"stop"}
```

Response:

```json
{"type":"stopped"}
```

Errors use `type`, `code`, and `detail` fields.

## Structure

```text
app/auth/jwt.py             Mock authentication verifier
app/live/messages.py        Pydantic protocol models
app/live/session.py         Audio counters and validation
app/routers/live.py         /live/transcribe endpoint
app/routers/websocket.py    /live/echo endpoint
app/main.py                 FastAPI app registration
tests/                      Auth, session, live protocol, and echo tests
scripts/live_client.py      WAV streaming client
scripts/create_test_audio.py WAV test generator
docs/LIVE_TRANSCRIPTION.md  Detailed protocol documentation
```

## Technologies

Python, FastAPI, Uvicorn, Pydantic, pytest, httpx, and websockets.

## Installation and running

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Endpoints:

```text
ws://127.0.0.1:8000/live/transcribe
ws://127.0.0.1:8000/live/echo
```

Generate and stream practice audio:

```powershell
python scripts/create_test_audio.py
python scripts/live_client.py data/test_audio.wav
```

Generated audio is not committed.

## Tests

Run:

```powershell
python -m pytest -q
```

The suite covers authentication, session validation, start/stop/error protocol behavior, chunk counting, and the echo route. During preparation, authentication and session tests passed. The combined WebSocket run stalled at `test_start_message_receives_ready_response` under the available FastAPI/Starlette TestClient environment and was interrupted; therefore, no complete-suite pass is claimed.

## Limitations

Authentication is a deterministic mock and does not verify real Clerk JWT signatures. Audio is counted but not decoded or transcribed. No persistent session store, production connection manager, partial/final transcript messages, or diarization is implemented.
