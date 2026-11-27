import threading, time
from decisions_qualify.engine import RateLimiter


def test_rate_limiter_spaces_starts_across_threads():
    lim = RateLimiter(rpm=1200)            # one start every 50 ms
    starts = []
    lock = threading.Lock()

    def go():
        lim.wait()
        with lock:
            starts.append(time.monotonic())

    ts = [threading.Thread(target=go) for _ in range(8)]
    t0 = time.monotonic()
    for t in ts: t.start()
    for t in ts: t.join()
    assert len(starts) == 8
    assert max(starts) - t0 >= 7 * 0.05 * 0.9       # eight starts need at least seven intervals
    gaps = sorted(b - a for a, b in zip(sorted(starts), sorted(starts)[1:]))
    assert gaps[0] >= 0.045


def test_rate_limiter_none_is_free():
    lim = RateLimiter(None)
    t0 = time.monotonic()
    for _ in range(100): lim.wait()
    assert time.monotonic() - t0 < 0.1
