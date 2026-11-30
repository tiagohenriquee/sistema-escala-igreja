"""Proteção contra força bruta no login.

Conta as falhas recentes por IP e por usuário (janela deslizante). Ao passar do
limite, o login fica bloqueado temporariamente e a API responde 429 com
``Retry-After``. Fica em memória: basta para uma única instância (Render free);
reiniciar o processo zera os contadores.
"""

from __future__ import annotations

import threading
import time
from collections import deque


class LoginGuard:
    def __init__(
        self,
        *,
        max_failures_per_user: int,
        max_failures_per_ip: int,
        window_seconds: int,
        lockout_seconds: int,
        clock=time.monotonic,
    ) -> None:
        self.max_failures_per_user = max_failures_per_user
        self.max_failures_per_ip = max_failures_per_ip
        self.window_seconds = window_seconds
        self.lockout_seconds = lockout_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._failures: dict[str, deque[float]] = {}
        self._locked_until: dict[str, float] = {}

    @staticmethod
    def _keys(ip: str, username: str) -> tuple[str, str]:
        return f"ip:{ip}", f"user:{username}"

    def _prune(self, key: str, now: float) -> deque[float]:
        attempts = self._failures.setdefault(key, deque())
        while attempts and now - attempts[0] > self.window_seconds:
            attempts.popleft()
        return attempts

    def retry_after(self, ip: str, username: str) -> int:
        """Segundos até poder tentar de novo (0 = liberado)."""
        now = self._clock()
        with self._lock:
            wait = 0.0
            for key in self._keys(ip, username):
                until = self._locked_until.get(key)
                if until is None:
                    continue
                if until <= now:
                    self._locked_until.pop(key, None)
                    continue
                wait = max(wait, until - now)
            return int(wait) + (1 if wait else 0)

    def register_failure(self, ip: str, username: str) -> None:
        now = self._clock()
        ip_key, user_key = self._keys(ip, username)
        with self._lock:
            for key, limit in ((ip_key, self.max_failures_per_ip), (user_key, self.max_failures_per_user)):
                attempts = self._prune(key, now)
                attempts.append(now)
                if len(attempts) >= limit:
                    self._locked_until[key] = now + self.lockout_seconds
                    attempts.clear()
            self._gc(now)

    def register_success(self, ip: str, username: str) -> None:
        with self._lock:
            for key in self._keys(ip, username):
                self._failures.pop(key, None)
                self._locked_until.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()

    def _gc(self, now: float) -> None:
        # Evita crescer sem limite com IPs/usuários aleatórios.
        if len(self._failures) < 5000:
            return
        for key in [k for k, v in self._failures.items() if not v or now - v[-1] > self.window_seconds]:
            self._failures.pop(key, None)
        for key in [k for k, until in self._locked_until.items() if until <= now]:
            self._locked_until.pop(key, None)
