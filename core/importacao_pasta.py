"""Importa fotos e vídeos de pastas do computador para a galeria.

planejar() só lê e classifica (nada sai do computador).
enviar() manda os arquivos novos ao Cloudinary e registra cada um na cidade.
Um arquivo já enviado é reconhecido pelo resumo (MD5) do conteúdo, então
rodar de novo nunca duplica e continua de onde parou.
"""
import hashlib
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from django.db import transaction

from .models import Cidade, Midia, Pais
from .painel.envio import PASTA, registrar

EXT_FOTO = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
EXT_VIDEO = {".mp4", ".mov"}
LIMITE = {"foto": 10 * 1024 * 1024, "video": 100 * 1024 * 1024}
MINIATURA = 20 * 1024  # fotos menores que isso são restos de página salva (ícones, avatares)
WHATSAPP = re.compile(r"WhatsApp (?:Image|Video) (\d{4})-(\d{2})-(\d{2}) at", re.IGNORECASE)


@dataclass
class Item:
    caminho: Path
    relativo: str
    situacao: str          # novo | ja_existe | repetido | ignorado | sem_destino
    tipo: str = ""
    destino: tuple | None = None
    resumo: str = ""
    motivo: str = ""


@dataclass
class RelatorioEnvio:
    enviados: int = 0
    erros: list = field(default_factory=list)
    resumo_confere: int = 0   # quantos etags do Cloudinary bateram com o MD5 calculado aqui


def data_do_nome(nome):
    achado = WHATSAPP.search(nome)
    if not achado:
        return None
    try:
        return date(*(int(x) for x in achado.groups()))
    except ValueError:
        return None


def destino(pasta_relativa, mapa):
    """Linha do mapa da pasta mais próxima (ela mesma ou a mais funda acima dela)."""
    partes = Path(pasta_relativa).parts
    for fim in range(len(partes), 0, -1):
        chave = "/".join(partes[:fim])
        if chave in mapa and not chave.startswith("_"):
            return tuple(mapa[chave])
    return None


def conteudo_confere(caminho, tipo):
    """Olha os primeiros bytes: um .mp4 que na verdade é página salva não passa."""
    with open(caminho, "rb") as f:
        cabeca = f.read(16)
    if tipo == "video":
        return cabeca[4:8] == b"ftyp"
    return (cabeca.startswith(b"\xff\xd8\xff") or cabeca.startswith(b"\x89PNG")
            or (cabeca[:4] == b"RIFF" and cabeca[8:12] == b"WEBP")
            or cabeca[4:12] in (b"ftypavif", b"ftypavis"))


def _ordem_natural(texto):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", texto)]


def _md5(caminho):
    h = hashlib.md5()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def planejar(raiz, mapa):
    raiz = Path(raiz)
    conhecidos = set(Midia.objects.exclude(resumo="").values_list("resumo", flat=True))
    vistos = set()
    itens = []
    for pasta, subpastas, arquivos in os.walk(raiz):
        subpastas.sort(key=_ordem_natural)
        rel_pasta = Path(pasta).relative_to(raiz).as_posix()
        # Live Photo do iPhone: IMG_0888.JPEG + IMG_0888.MOV (2-3 s de movimento). Fica só a foto.
        fotos_da_pasta = {Path(n).stem.lower() for n in arquivos if Path(n).suffix.lower() in EXT_FOTO}
        for nome in sorted(arquivos, key=_ordem_natural):
            caminho = Path(pasta) / nome
            relativo = (Path(rel_pasta) / nome).as_posix() if rel_pasta != "." else nome
            ext = caminho.suffix.lower()
            tipo = "foto" if ext in EXT_FOTO else "video" if ext in EXT_VIDEO else ""
            item = Item(caminho=caminho, relativo=relativo, situacao="ignorado", tipo=tipo)
            itens.append(item)
            if not tipo:
                item.motivo = "não é foto nem vídeo"
                continue
            if tipo == "video" and caminho.stem.lower() in fotos_da_pasta:
                item.motivo = "parte animada de Live Photo (fica só a foto)"
                continue
            tamanho = caminho.stat().st_size
            if tipo == "foto" and tamanho < MINIATURA:
                item.motivo = "miniatura (menos de 20 KB)"
                continue
            if tamanho > LIMITE[tipo]:
                item.motivo = f"grande demais ({tamanho // (1024 * 1024)} MB)"
                continue
            if not conteudo_confere(caminho, tipo):
                item.motivo = "não é um vídeo de verdade" if tipo == "video" else "não é uma foto de verdade"
                continue
            item.destino = destino(rel_pasta if rel_pasta != "." else "", mapa)
            if item.destino is None:
                item.situacao, item.motivo = "sem_destino", "pasta sem linha no mapa"
                continue
            item.resumo = _md5(caminho)
            if item.resumo in conhecidos:
                item.situacao = "ja_existe"
            elif item.resumo in vistos:
                item.situacao = "repetido"
            else:
                item.situacao = "novo"
                vistos.add(item.resumo)
    return itens


def versoes_prontas_do_video():
    """Versões que o site pede de cada vídeo (mp4 leve e quadros em jpg), geradas pelo
    Cloudinary logo após o envio. Vídeos grandes (.mov do iPhone, mais de 40 MB) não
    são convertidos "na hora" no plano grátis, então pedimos tudo pronto de antemão."""
    from .midia import TRANSFORMACOES
    versoes = [{"quality": "auto", "format": "mp4"}]
    for tamanho in ("mini", "postal", "grande"):
        quadro = {k: v for k, v in TRANSFORMACOES[tamanho].items() if k not in ("fetch_format", "gravity")}
        versoes.append({**quadro, "start_offset": 0, "format": "jpg"})
    return versoes


def _cidade(pais_nome, cidade_nome):
    pais, _ = Pais.objects.get_or_create(nome=pais_nome)
    cidade, _ = Cidade.objects.get_or_create(nome=cidade_nome, pais=pais)
    return cidade


def _enviar_ao_cloudinary(caminho, **opcoes):
    import cloudinary.uploader
    if opcoes.get("resource_type") == "video":
        # Em pedaços de 6 MB: numa conexão lenta, um envio único longo costuma cair.
        return cloudinary.uploader.upload_large(caminho, chunk_size=6 * 1024 * 1024, timeout=600, **opcoes)
    return cloudinary.uploader.upload(caminho, timeout=300, **opcoes)


def enviar(itens, enviar_arquivo=_enviar_ao_cloudinary, avisar=lambda texto: None):
    rel = RelatorioEnvio()
    novos = [i for i in itens if i.situacao == "novo"]
    for n, item in enumerate(novos, 1):
        if Midia.objects.filter(resumo=item.resumo).exists():  # outra rodada já enviou
            continue
        try:
            resposta = enviar_arquivo(
                str(item.caminho),
                public_id=f"{PASTA}/{uuid.uuid4().hex}",
                resource_type="video" if item.tipo == "video" else "image",
                media_metadata=True,
                **({"eager": versoes_prontas_do_video(), "eager_async": True} if item.tipo == "video" else {}),
            )
            with transaction.atomic():
                midia = registrar(resposta, _cidade(*item.destino))
                if (resposta.get("etag") or "") == item.resumo:
                    rel.resumo_confere += 1
                midia.resumo = item.resumo
                midia.data_registro = midia.data_registro or data_do_nome(item.caminho.name)
                midia.save(update_fields=["resumo", "data_registro"])
            rel.enviados += 1
            avisar(f"[{n}/{len(novos)}] {item.relativo} → {item.destino[1]}")
        except Exception as erro:  # um arquivo com problema não para os outros
            motivo = f"{type(erro).__name__}: {str(erro)[:200]}"
            rel.erros.append(f"{item.relativo}: {motivo}")
            avisar(f"[{n}/{len(novos)}] {item.relativo}: não foi ({motivo})")
    return rel
