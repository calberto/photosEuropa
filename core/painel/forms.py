from django import forms
from django.contrib.auth.forms import AuthenticationForm

from core.acesso import TAMANHO_MINIMO

LOGIN_INVALIDO = "Usuário ou senha não conferem. Confira e tente de novo."


class EntrarPainelForm(AuthenticationForm):
    error_messages = {"invalid_login": LOGIN_INVALIDO, "inactive": LOGIN_INVALIDO}

    def confirm_login_allowed(self, user):
        # Só a administradora entra no painel.
        if not (user.is_active and user.is_staff):
            raise forms.ValidationError(LOGIN_INVALIDO, code="invalid_login")


class SenhaVisitanteForm(forms.Form):
    nova = forms.CharField(label="Nova senha de visitante", widget=forms.PasswordInput(render_value=False))
    confirmacao = forms.CharField(label="Repita a senha", widget=forms.PasswordInput(render_value=False))

    def clean(self):
        dados = super().clean()
        nova = (dados.get("nova") or "").strip()
        if nova and nova != (dados.get("confirmacao") or "").strip():
            raise forms.ValidationError("As duas senhas não são iguais. Digite de novo, com calma.")
        if nova and len(nova) < TAMANHO_MINIMO:
            raise forms.ValidationError(f"A senha precisa ter pelo menos {TAMANHO_MINIMO} caracteres.")
        return dados
