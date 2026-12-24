import json
from collections import Counter, defaultdict
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.importacao_pasta import enviar, planejar
from core.models import Cidade
from core.painel.envio import envio_configurado

NOMES = {
    "novo": "novas", "ja_existe": "já na galeria", "repetido": "repetidas na pasta",
    "ignorado": "ignoradas", "sem_destino": "sem destino",
}


class Command(BaseCommand):
    help = ("Importa fotos e vídeos de uma pasta do computador. Sem --enviar, só mostra o que faria. "
            "Pode rodar várias vezes: o que já foi enviado é reconhecido e não se repete.")

    def add_arguments(self, parser):
        parser.add_argument("pasta")
        parser.add_argument("--mapa", default=settings.BASE_DIR / "dados_iniciais" / "pastas.json")
        parser.add_argument("--enviar", action="store_true", help="envia de verdade ao Cloudinary")
        parser.add_argument("--detalhes", action="store_true", help="lista arquivo por arquivo")

    def handle(self, *args, **op):
        raiz = Path(op["pasta"])
        if not raiz.is_dir():
            raise CommandError(f"Pasta não encontrada: {raiz}")
        mapa = json.loads(Path(op["mapa"]).read_text(encoding="utf-8"))
        itens = planejar(raiz, mapa)

        por_pasta = defaultdict(Counter)
        for i in itens:
            por_pasta[str(Path(i.relativo).parent)][i.situacao] += 1
        destinos = {str(Path(i.relativo).parent): i.destino for i in itens if i.destino}
        for pasta in sorted(por_pasta):
            cont = por_pasta[pasta]
            alvo = " / ".join(destinos[pasta]) if pasta in destinos else "—"
            partes = ", ".join(f"{cont[k]} {NOMES[k]}" for k in NOMES if cont[k])
            self.stdout.write(f"{pasta}  →  {alvo}:  {partes}")

        motivos = Counter(i.motivo for i in itens if i.situacao in ("ignorado", "sem_destino"))
        if motivos:
            self.stdout.write("Ignoradas por motivo: " + "; ".join(f"{n} {m}" for m, n in motivos.most_common()))
        novos = [i for i in itens if i.situacao == "novo"]
        total = sum(i.caminho.stat().st_size for i in novos) / 1e6
        videos = sum(i.tipo == "video" for i in novos)
        self.stdout.write(self.style.SUCCESS(
            f"Total: {len(novos)} novas ({videos} vídeos, {total:.1f} MB), "
            f"{sum(i.situacao == 'ja_existe' for i in itens)} já na galeria, "
            f"{sum(i.situacao == 'repetido' for i in itens)} repetidas."))
        cidades_novas = sorted({i.destino for i in novos} - set(Cidade.objects.values_list("pais__nome", "nome")))
        if cidades_novas:
            self.stdout.write("Cidades que serão criadas: " + ", ".join(f"{c} ({p})" for p, c in cidades_novas))
        if op["detalhes"]:
            for i in itens:
                self.stdout.write(f"  {i.situacao:11} {i.relativo}" + (f"  ({i.motivo})" if i.motivo else ""))

        if not op["enviar"]:
            self.stdout.write("Simulação: nada foi enviado. Para enviar, rode de novo com --enviar.")
            return
        if not envio_configurado():
            raise CommandError("Falta a chave do Cloudinary (CLOUDINARY_URL no .env).")
        rel = enviar(itens, avisar=self.stdout.write)
        self.stdout.write(self.style.SUCCESS(
            f"Enviadas: {rel.enviados}. Com problema: {len(rel.erros)}. "
            f"Resumo conferido pelo Cloudinary: {rel.resumo_confere}/{rel.enviados}."))
        for erro in rel.erros:
            self.stdout.write(self.style.WARNING(f"  {erro} — rode de novo para tentar outra vez."))
