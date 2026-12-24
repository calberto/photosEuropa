from django.contrib.auth.hashers import PBKDF2PasswordHasher


class PBKDF2RapidoParaTestes(PBKDF2PasswordHasher):
    """Mesmo algoritmo (pbkdf2_sha256), com poucas iterações. Usado só nos testes."""

    iterations = 1000
