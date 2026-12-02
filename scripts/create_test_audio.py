
import math
import struct
import wave


SAMPLE_RATE = 16000
DURATION_SECONDS = 10
CHANNELS = 1
SAMPLE_WIDTH = 2

OUTPUT_FILE = "data/test_audio.wav"

FREQUENCY = 440
AMPLITUDE = 10000


def generate_audio() -> None:
    total_samples = SAMPLE_RATE * DURATION_SECONDS

    with wave.open(OUTPUT_FILE, "wb") as audio_file:
        audio_file.setnchannels(CHANNELS)
        audio_file.setsampwidth(SAMPLE_WIDTH)
        audio_file.setframerate(SAMPLE_RATE)

        for sample_index in range(total_samples):
            time_value = sample_index / SAMPLE_RATE

            sample_value = int(
                AMPLITUDE
                * math.sin(2 * math.pi * FREQUENCY * time_value)
            )

            audio_file.writeframesraw(
                struct.pack("<h", sample_value)
            )

    print(f"Audio generated successfully: {OUTPUT_FILE}")
    print(f"Duration: {DURATION_SECONDS} seconds")
    print(f"Sample rate: {SAMPLE_RATE} Hz")
    print(f"Channels: {CHANNELS}")
    print(f"Sample width: {SAMPLE_WIDTH * 8} bits")


if __name__ == "__main__":
    generate_audio()

