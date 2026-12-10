"""Limite de tentativas de login com falha, por IP e por e-mail.

Fica em memória: serve para um único processo. Com vários workers, trocar por
um armazenamento compartilhado (tabela ou Redis).
"""

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class LimitadorTentativas:
    def __init__(
        self,
        max_falhas: int,
        janela_segundos: int,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max = max_falhas
        self._janela = janela_segundos
        self._relogio = relogio
        self._falhas: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _limpar_antigas(self, chave: str, agora: float) -> deque[float] | None:
        fila = self._falhas.get(chave)
        if fila is None:
            return None
        while fila and agora - fila[0] >= self._janela:
            fila.popleft()
        if not fila:
            del self._falhas[chave]
            return None
        return fila

    def espera(self, *chaves: str) -> int:
        """Segundos até poder tentar de novo; 0 se liberado."""
        agora = self._relogio()
        maior = 0.0
        with self._lock:
            for chave in chaves:
                fila = self._limpar_antigas(chave, agora)
                if fila is not None and len(fila) >= self._max:
                    maior = max(maior, self._janela - (agora - fila[0]))
        return math.ceil(maior)

    def registrar_falha(self, *chaves: str) -> None:
        agora = self._relogio()
        with self._lock:
            for chave in chaves:
                self._limpar_antigas(chave, agora)
                self._falhas.setdefault(chave, deque()).append(agora)

    def limpar(self, *chaves: str) -> None:
        with self._lock:
            for chave in chaves:
                self._falhas.pop(chave, None)
