from app.core.login_guard import LoginGuard


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def make_guard(clock):
    return LoginGuard(
        max_failures_per_user=3,
        max_failures_per_ip=5,
        window_seconds=60,
        lockout_seconds=120,
        clock=clock,
    )


def test_locks_user_after_limit_and_unlocks_after_lockout():
    clock = FakeClock()
    guard = make_guard(clock)
    for _ in range(3):
        guard.register_failure("1.1.1.1", "admin")
    assert guard.retry_after("1.1.1.1", "admin") > 0
    # Outro IP tentando o mesmo usuário também fica bloqueado.
    assert guard.retry_after("2.2.2.2", "admin") > 0
    clock.now += 121
    assert guard.retry_after("1.1.1.1", "admin") == 0


def test_failures_outside_window_do_not_count():
    clock = FakeClock()
    guard = make_guard(clock)
    guard.register_failure("1.1.1.1", "admin")
    guard.register_failure("1.1.1.1", "admin")
    clock.now += 61
    guard.register_failure("1.1.1.1", "admin")
    assert guard.retry_after("1.1.1.1", "admin") == 0


def test_ip_limit_blocks_spraying_many_usernames():
    clock = FakeClock()
    guard = make_guard(clock)
    for i in range(5):
        guard.register_failure("9.9.9.9", f"user{i}")
    assert guard.retry_after("9.9.9.9", "outro") > 0


def test_success_clears_failures():
    clock = FakeClock()
    guard = make_guard(clock)
    guard.register_failure("1.1.1.1", "admin")
    guard.register_failure("1.1.1.1", "admin")
    guard.register_success("1.1.1.1", "admin")
    guard.register_failure("1.1.1.1", "admin")
    assert guard.retry_after("1.1.1.1", "admin") == 0
