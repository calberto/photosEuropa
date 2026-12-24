import pytest
from django.core.management import CommandError, call_command
from django.db import OperationalError

from core.management.commands import esperar_banco


class ConexaoFalsa:
    def __init__(self, falhas):
        self.falhas = falhas
        self.tentativas = 0

    def ensure_connection(self):
        self.tentativas += 1
        if self.tentativas <= self.falhas:
            raise OperationalError("could not translate host name")

    def close(self):
        pass


def test_espera_ate_o_banco_responder(monkeypatch):
    falsa = ConexaoFalsa(falhas=3)
    monkeypatch.setattr(esperar_banco, "connection", falsa)
    monkeypatch.setattr(esperar_banco.time, "sleep", lambda s: None)
    call_command("esperar_banco")
    assert falsa.tentativas == 4


def test_desiste_depois_do_limite(monkeypatch):
    falsa = ConexaoFalsa(falhas=999)
    monkeypatch.setattr(esperar_banco, "connection", falsa)
    monkeypatch.setattr(esperar_banco.time, "sleep", lambda s: None)
    with pytest.raises(CommandError, match="banco"):
        call_command("esperar_banco", "--segundos", "10")
    assert falsa.tentativas == 5
