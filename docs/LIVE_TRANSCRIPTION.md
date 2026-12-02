
# Live Audio WebSocket API

## 1. Overview

This document describes the backend WebSocket endpoint used to receive live audio from a client.

The backend:
- Accepts a WebSocket connection.
- Validates the client's start message.
- Authenticates the user.
- Receives binary audio chunks.
- Tracks received audio bytes and duration.
- Handles stop messages and unexpected disconnections.

**Note:** This endpoint currently receives and counts audio. It does not perform speech recognition or transcription.

## 2. WebSocket Endpoint

```text
ws://127.0.0.1:8000/live/transcribe
```

The endpoint uses the WebSocket protocol.

## 3. Audio Format

The client must send audio with these properties:

| Property | Required value |
|---|---|
| Sample rate | 16000 Hz |
| Channels | 1 (mono) |
| Sample format | PCM |
| Sample width | 16 bits |
| Bytes per sample | 2 |
| Maximum chunk size | 32000 bytes |
| Maximum session duration | 600 seconds |

At 16 kHz, mono, 16-bit PCM:

```text
16000 samples/second x 1 channel x 2 bytes
= 32000 bytes/second
```

Therefore, 32000 bytes represent one second of audio.

## 4. Client-to-Server Messages

### 4.1 Start message

The first client message must be a JSON text message.

```json
{
  "type": "start",
  "token": "<login token>",
  "sample_rate": 16000
}
```

Fields:

- `type`: Must be `start`.
- `token`: User authentication token.
- `sample_rate`: Must be 16000.

The backend waits a maximum of 10 seconds for this message.

### 4.2 Binary audio messages

After successful authentication, the client sends audio as binary WebSocket messages.

Each message contains raw PCM audio bytes, not JSON.

Example:

```python
await websocket.send(audio_chunk)
```

The backend counts the received chunks and calculates their total duration.

### 4.3 Stop message

When audio streaming is complete, the client sends:

```json
{
  "type": "stop"
}
```

The backend responds with a stopped message and closes the connection.

## 5. Server-to-Client Messages

All server responses are JSON text messages.

### 5.1 Ready

Sent after successful start-message validation and authentication.

```json
{
  "type": "ready",
  "session_id": "unique-session-id"
}
```

### 5.2 Stopped

Sent after the client sends a valid stop message.

```json
{
  "type": "stopped"
}
```

### 5.3 Error

Errors use this structure:

```json
{
  "type": "error",
  "code": "auth_failed",
  "detail": "Authentication failed. Invalid token."
}
```

Possible error codes:

| Code | Meaning |
|---|---|
| `start_timeout` | Start message was not received within 10 seconds |
| `invalid_start_message` | First message was not a valid start message |
| `start_required` | Audio was received before the start message |
| `unsupported_sample_rate` | Sample rate is not 16000 Hz |
| `auth_failed` | Authentication failed |
| `invalid_audio_chunk` | Audio chunk is empty, too large, or exceeds the session limit |
| `invalid_message` | Invalid stop or other text message |

### 5.4 Planned transcription messages (not currently emitted)

The following message formats are part of the planned live transcription contract. The current LT-05 endpoint does not generate these messages because speech recognition is not implemented yet.

#### Partial transcription

A partial message represents an unfinished transcription result.

```json
{
  "type": "partial",
  "utterance_id": 3,
  "text": "so the plan for"
}
```

#### Final transcription

A final message represents the completed transcription of an utterance.

```json
{
  "type": "final",
  "utterance_id": 3,
  "text": "So the plan for Friday is ready.",
  "start": 12.4,
  "end": 15.9
}
```

## 6. Session Handling

Each authenticated connection creates a `LiveSession`.

The session tracks:

- Unique session ID.
- Authenticated user ID.
- Number of audio chunks received.
- Total audio bytes received.
- Total audio duration.
- Progress logging once each whole second is reached.

The backend rejects:

- Empty audio chunks.
- Audio chunks larger than 32000 bytes.
- Sessions exceeding 600 seconds of audio.
- Audio received before the start message.

When a client disconnects unexpectedly, the backend logs the session summary.

## 7. WebSocket Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant Backend
    participant Auth
    participant Session

    Client->>Backend: Connect to /live/transcribe
    Backend->>Client: Accept connection

    Client->>Backend: Start message with token
    Backend->>Backend: Validate start message

    Backend->>Auth: Verify authentication token
    Auth-->>Backend: Authentication result

    alt Authentication successful
        Backend->>Session: Create LiveSession
        Backend-->>Client: ready + session_id

        loop Audio streaming
            Client->>Backend: Binary PCM audio chunk
            Backend->>Session: Count bytes and duration
        end

        Client->>Backend: Stop message
        Backend-->>Client: stopped
        Backend->>Backend: Close connection
    else Authentication failed
        Backend-->>Client: auth_failed error
        Backend->>Backend: Close connection
    end
```

## 8. Important Implementation Note

The current local practice project uses a mock authentication verifier for testing.

It accepts the test token:

```text
valid-test-token
```

This mock does not verify real Clerk JWT signatures or claims. Production use requires proper Clerk JWT verification.

## 9. Current Scope

Included:
- WebSocket connection.
- Start-message validation.
- Mock authentication.
- Binary audio reception.
- Session tracking.
- Stop handling.
- Unexpected disconnect handling.
- Error responses.

Not included:
- Speech-to-text transcription.
- Generating partial transcription results.
- Generating final transcription results.
- Speaker diarization.

These are outside the current LT-05 implementation scope.

