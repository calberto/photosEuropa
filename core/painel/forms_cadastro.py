from django import forms
from django.db.models import Q

from core.models import Cidade, Local, Midia, Pais, Viagem

from .midias import mudou_de_cidade


class EstiloPainel:
    """Aplica a classe visual do painel a todos os campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "campo")


class PaisForm(EstiloPainel, forms.ModelForm):
    class Meta:
        model = Pais
        fields = ["nome", "ordem"]
        labels = {"nome": "Nome do país", "ordem": "Ordem na página inicial (menor aparece antes)"}
        error_messages = {"nome": {"unique": "Já existe um país com esse nome."}}


class ViagemForm(EstiloPainel, forms.ModelForm):
    class Meta:
        model = Viagem
        fields = ["nome", "data_inicio", "data_fim", "descricao"]
        labels = {"nome": "Nome da viagem", "data_inicio": "Ida", "data_fim": "Volta",
                  "descricao": "Descrição (opcional)"}
        widgets = {
            "data_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "data_fim": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "descricao": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        dados = super().clean()
        ida, volta = dados.get("data_inicio"), dados.get("data_fim")
        if ida and volta and volta < ida:
            raise forms.ValidationError("A volta não pode ser antes da ida.")
        return dados


class CidadeForm(EstiloPainel, forms.ModelForm):
    class Meta:
        model = Cidade
        fields = ["nome", "pais"]
        labels = {"nome": "Nome da cidade", "pais": "País"}
        error_messages = {
            forms.models.NON_FIELD_ERRORS: {"unique_together": "Essa cidade já está cadastrada nesse país."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pais"].queryset = Pais.objects.filter(ativa=True)
        self.fields["pais"].empty_label = "Escolha o país"


class LocalForm(EstiloPainel, forms.ModelForm):
    class Meta:
        model = Local
        fields = ["nome"]
        labels = {"nome": "Nome do local ou ponto turístico"}


class MidiaForm(EstiloPainel, forms.ModelForm):
    class Meta:
        model = Midia
        fields = ["titulo", "descricao", "data_registro", "cidade", "viagem", "local", "destaque"]
        labels = {
            "titulo": "Título (opcional — sem título, aparece o nome da cidade)",
            "descricao": "Descrição (opcional)",
            "data_registro": "Data da foto",
            "viagem": "Viagem (opcional)",
            "local": "Local (opcional)",
            "destaque": "Mostrar na capa da página inicial",
        }
        widgets = {
            "data_registro": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "descricao": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["destaque"].widget.attrs["class"] = ""
        atual = self.instance if self.instance.pk else None
        self.cidade_antiga = atual.cidade if atual else None
        # As opções incluem o valor atual mesmo arquivado, para não perdê-lo ao salvar.
        self.fields["cidade"].queryset = (Cidade.objects.filter(Q(ativa=True) | Q(pk=getattr(atual, "cidade_id", None)))
                                          .select_related("pais"))
        self.fields["viagem"].queryset = Viagem.objects.filter(Q(ativa=True) | Q(pk=getattr(atual, "viagem_id", None)))
        # Locais de todas as cidades (o nome mostra a cidade); a regra de cidade é conferida no clean.
        self.fields["local"].queryset = (Local.objects.filter(Q(ativa=True, cidade__ativa=True)
                                                              | Q(pk=getattr(atual, "local_id", None)))
                                         .select_related("cidade"))

    def clean(self):
        dados = super().clean()
        local, cidade = dados.get("local"), dados.get("cidade")
        if local and cidade and local.cidade_id != cidade.pk:
            mudou = self.cidade_antiga and self.cidade_antiga.pk != cidade.pk
            if mudou and local.pk == self.instance.local_id:
                dados["local"] = None  # trocou de cidade e manteve o local antigo: o local sai
            else:
                self.add_error("local", "Esse local é de outra cidade.")
        return dados

    def save(self, commit=True):
        midia = super().save(commit)
        if commit and self.cidade_antiga and self.cidade_antiga.pk != midia.cidade_id:
            mudou_de_cidade(midia, self.cidade_antiga)
        return midia
