import asyncio

asyncio.set_event_loop(asyncio.new_event_loop())  # pytgcalls grabs a loop at import time

import numpy as np

from telegram_voice_relay import mix_frames, redact, take_mixed_tick, trim_buffer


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


def test_take_mixed_tick_keeps_real_time_with_split_updates():
    # ntgcalls chunk mode: each speaker's 10ms frame is its own update (see _forward_stream).
    tick, frame = 8, 4  # 20ms tick, 10ms frames, in bytes
    a, b = np.array([100, 100], "<i2").tobytes(), np.array([10, 10], "<i2").tobytes()
    buffers: dict[int, bytearray] = {}
    for _ in range(2):  # 20ms of audio from two speakers, delivered as 4 separate updates
        for ssrc, data in ((1, a), (2, b)):
            buffers.setdefault(ssrc, bytearray()).extend(data)
    out, dropped = take_mixed_tick(buffers, tick, 100, 2)
    assert len(out) == tick and dropped == 0 and not buffers  # exactly one tick, nothing left over
    assert np.frombuffer(out, "<i2").tolist() == [110] * 4
    out, _ = take_mixed_tick(buffers, tick, 100, 2)
    assert out == bytes(tick)  # no audio pending -> silence
    buffers = {1: bytearray(range(10))}
    out, dropped = take_mixed_tick(buffers, 4, 6, 2)
    assert dropped == 4 and out == bytes(range(4, 8))  # oldest audio dropped past the cap


if __name__ == "__main__":
    test_mix_frames_sums_and_clips()
    test_trim_buffer_keeps_alignment()
    test_redact_hides_stream_key()
    test_take_mixed_tick_keeps_real_time_with_split_updates()
    print("ok")
