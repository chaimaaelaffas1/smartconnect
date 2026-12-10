from app.core.rate_limit import SlidingWindowLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_allows_up_to_limit_then_blocks():
    limiter = SlidingWindowLimiter(3, 60, clock=FakeClock())
    assert [limiter.hit("ip") for _ in range(3)] == [0, 0, 0]
    assert limiter.hit("ip") > 0  # 4e requête : bloquée


def test_keys_are_independent():
    limiter = SlidingWindowLimiter(1, 60, clock=FakeClock())
    assert limiter.hit("a") == 0
    assert limiter.hit("b") == 0
    assert limiter.hit("a") > 0


def test_window_expires():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(1, 60, clock=clock)
    assert limiter.hit("ip") == 0
    assert limiter.hit("ip") > 0
    clock.now += 61
    assert limiter.hit("ip") == 0


def test_retry_after_is_reasonable():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(1, 60, clock=clock)
    limiter.hit("ip")
    clock.now += 10
    assert 49 <= limiter.hit("ip") <= 50


def test_reset_unblocks():
    limiter = SlidingWindowLimiter(1, 60, clock=FakeClock())
    limiter.hit("ip")
    limiter.reset("ip")
    assert limiter.hit("ip") == 0
