import asyncio

asyncio.set_event_loop(asyncio.new_event_loop())  # pytgcalls grabs a loop at import time

import numpy as np

from telegram_voice_relay import mix_frames, redact, trim_buffer


def test_mix_frames_sums_and_clips():
    a = np.array([30000, -30000, 100], "<i2").tobytes()
    b = np.array([10000, -10000, 1], "<i2").tobytes()
    assert np.frombuffer(mix_frames([a, b]), "<i2").tolist() == [32767, -32768, 101]
    assert mix_frames([a]) == a


def test_trim_buffer_keeps_alignment():
    buf = bytearray(range(10))
    assert trim_buffer(buf, 5, 4) == 8 and buf == bytearray([8, 9])
    buf = bytearray(4)
    assert trim_buffer(buf, 8, 4) == 0 and len(buf) == 4


def test_redact_hides_stream_key():
    cmd = "x -f flv rtmps://a.rtmps.youtube.com:443/live2/abcd-1234 -y"
    assert redact(cmd) == "x -f flv rtmps://a.rtmps.youtube.com:443/live2/<redacted> -y"
    assert redact("rtmp://host/app/key'") == "rtmp://host/app/<redacted>'"
    assert redact("Error opening output rtmp://h/app/k1: I/O") == "Error opening output rtmp://h/app/<redacted>: I/O"


if __name__ == "__main__":
    test_mix_frames_sums_and_clips()
    test_trim_buffer_keeps_alignment()
    test_redact_hides_stream_key()
    print("ok")
