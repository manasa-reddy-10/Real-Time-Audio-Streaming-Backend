
import argparse
import asyncio
import json
import wave

import websockets


SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2

CHUNK_DURATION_SECONDS = 0.25
CHUNK_SIZE = int(
    SAMPLE_RATE * CHANNELS * SAMPLE_WIDTH * CHUNK_DURATION_SECONDS
)

WEBSOCKET_URL = "ws://127.0.0.1:8000/live/transcribe"
TEST_TOKEN = "valid-test-token"


async def receive_response(websocket):
    response = await websocket.recv()

    if isinstance(response, str):
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return response

    return response


async def stream_audio(audio_path: str) -> None:
    with wave.open(audio_path, "rb") as audio_file:
        sample_rate = audio_file.getframerate()
        channels = audio_file.getnchannels()
        sample_width = audio_file.getsampwidth()

        if sample_rate != SAMPLE_RATE:
            raise ValueError("Audio must use a 16000 Hz sample rate.")

        if channels != CHANNELS:
            raise ValueError("Audio must be mono (1 channel).")

        if sample_width != SAMPLE_WIDTH:
            raise ValueError("Audio must use 16-bit samples.")

        print(f"Audio file: {audio_path}")
        print(f"Sample rate: {sample_rate} Hz")
        print(f"Channels: {channels}")
        print(f"Sample width: {sample_width * 8} bits")
        print(f"Chunk size: {CHUNK_SIZE} bytes")

        async with websockets.connect(WEBSOCKET_URL) as websocket:
            start_message = {
                "type": "start",
                "token": TEST_TOKEN,
                "sample_rate": SAMPLE_RATE,
            }

            await websocket.send(json.dumps(start_message))

            ready_response = await receive_response(websocket)
            print("Server:", ready_response)

            if not isinstance(ready_response, dict):
                return

            if ready_response.get("type") != "ready":
                return

            session_id = ready_response["session_id"]
            print(f"Session started: {session_id}")

            while True:
                audio_chunk = audio_file.readframes(
                    int(SAMPLE_RATE * CHUNK_DURATION_SECONDS)
                )

                if not audio_chunk:
                    break

                await websocket.send(audio_chunk)

                print(
                    f"Sent audio chunk: {len(audio_chunk)} bytes"
                )

                await asyncio.sleep(CHUNK_DURATION_SECONDS)

            stop_message = {"type": "stop"}
            await websocket.send(json.dumps(stop_message))

            stopped_response = await receive_response(websocket)
            print("Server:", stopped_response)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stream WAV audio to the live transcription WebSocket."
    )

    parser.add_argument(
        "audio_file",
        help="Path to a WAV file containing 16 kHz mono 16-bit PCM audio.",
    )

    args = parser.parse_args()

    asyncio.run(stream_audio(args.audio_file))


if __name__ == "__main__":
    main()

