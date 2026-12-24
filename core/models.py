from django.db import models
from django.utils.text import slugify

from .midia import url_midia


def slug_unico(instancia, texto, campo="slug"):
    """Gera um slug a partir do texto, acrescentando -2, -3... se já existir."""
    base = slugify(texto)[:45] or "item"
    slug, n = base, 2
    modelo = type(instancia)
    while modelo.objects.filter(**{campo: slug}).exclude(pk=instancia.pk).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class ComSlug(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, self.nome)
        super().save(*args, **kwargs)


class Pais(ComSlug):
    nome = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    ordem = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "País"
        verbose_name_plural = "Países"
        ordering = ["ordem", "nome"]

    def __str__(self):
        return self.nome


class Cidade(ComSlug):
    nome = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    pais = models.ForeignKey(Pais, on_delete=models.PROTECT, related_name="cidades")
    foto_capa = models.ForeignKey(
        "Midia", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    ativa = models.BooleanField(default=True)
    data_criacao = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cidades"
        unique_together = [("nome", "pais")]
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} ({self.pais})"


class Viagem(ComSlug):
    nome = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    data_inicio = models.DateField(null=True, blank=True)
    data_fim = models.DateField(null=True, blank=True)
    descricao = models.TextField(blank=True)
    ativa = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Viagens"
        ordering = ["-data_inicio", "nome"]

    def __str__(self):
        return self.nome


class Local(models.Model):
    nome = models.CharField(max_length=150)
    cidade = models.ForeignKey(Cidade, on_delete=models.PROTECT, related_name="locais")
    ativa = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Locais"
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} — {self.cidade.nome}"


class Midia(models.Model):
    TIPOS = [("foto", "Foto"), ("video", "Vídeo")]

    titulo = models.CharField(max_length=200, blank=True)
    descricao = models.TextField(blank=True)
    data_registro = models.DateField("data em que foi registrada", null=True, blank=True)
    cidade = models.ForeignKey(Cidade, on_delete=models.PROTECT, related_name="midias")
    viagem = models.ForeignKey(
        Viagem, on_delete=models.SET_NULL, null=True, blank=True, related_name="midias"
    )
    local = models.ForeignKey(
        Local, on_delete=models.SET_NULL, null=True, blank=True, related_name="midias"
    )
    tipo = models.CharField(max_length=5, choices=TIPOS)
    cloudinary_id = models.CharField(max_length=255, unique=True)
    formato = models.CharField(max_length=10)
    # MD5 do arquivo original: reconhece o que já foi enviado (evita duplicatas na importação).
    resumo = models.CharField(max_length=32, blank=True, db_index=True)
    ordem = models.PositiveIntegerField(default=0)
    destaque = models.BooleanField(default=False)
    ativa = models.BooleanField(default=True)
    data_upload = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mídia"
        verbose_name_plural = "Mídias"
        ordering = ["ordem", "data_registro", "id"]

    def __str__(self):
        return f"{self.titulo_exibicao} ({self.get_tipo_display()})"

    @property
    def titulo_exibicao(self):
        return self.titulo or self.cidade.nome

    @property
    def url_miniatura(self):
        return url_midia(self, "mini")

    @property
    def url_postal(self):
        return url_midia(self, "postal")

    @property
    def url_grande(self):
        return url_midia(self, "grande")

    @property
    def url_original(self):
        return url_midia(self, "original")


class Configuracao(models.Model):
    """Registro único (pk=1) com as configurações da galeria."""

    senha_visitante = models.CharField(max_length=128, blank=True)  # só o hash
    versao_senha = models.PositiveIntegerField(default=0)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuração"
        verbose_name_plural = "Configuração"

    def __str__(self):
        return "Configuração da galeria"

    @classmethod
    def atual(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config
