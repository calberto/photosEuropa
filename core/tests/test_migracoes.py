import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


def _migrar(alvo):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(alvo)
    return executor.loader.project_state(alvo).apps


@pytest.mark.django_db(transaction=True)
def test_dados_antigos_sobrevivem_a_migracao():
    apps_antigo = _migrar([("core", "0001_initial")])
    Cidade = apps_antigo.get_model("core", "Cidade")
    Fotografia = apps_antigo.get_model("core", "Fotografia")
    roma = Cidade.objects.create(nome="Roma", estado="SPQR", pais="Itália")
    Fotografia.objects.create(
        titulo="Imagem de Roma", descricao="x", cidade=roma,
        arquivo="https://res.cloudinary.com/dzaxuqtse/video/upload/v1/photoskeka/roma_1.mp4",
    )
    Fotografia.objects.create(titulo="t", descricao="x", cidade=roma, arquivo="media/belgica.mp4")

    executor = MigrationExecutor(connection)
    ultima = executor.loader.graph.leaf_nodes("core")
    apps_novo = _migrar(ultima)

    Pais = apps_novo.get_model("core", "Pais")
    CidadeNova = apps_novo.get_model("core", "Cidade")
    Midia = apps_novo.get_model("core", "Midia")
    assert Pais.objects.get().nome == "Itália"
    cidade = CidadeNova.objects.get()
    assert cidade.pais.nome == "Itália" and cidade.slug == "roma"
    video = Midia.objects.get(cloudinary_id="photoskeka/roma_1")
    assert (video.tipo, video.formato, video.ativa) == ("video", "mp4", True)
    local = Midia.objects.get(cloudinary_id="local/media/belgica.mp4")
    assert local.ativa is False
