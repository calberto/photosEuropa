# Viagem pela Europa (photosEuropa)

Álbum online privado das fotos e vídeos da viagem de 2025 por Portugal, Espanha e França.
É uma cópia adaptada do projeto **photosKeka** (pasta `projetos/Erica`): mesmo código Django,
mesmas telas, mesmo painel. As fotos vêm de `~/Imagens/viagemEuropa`.

- **Visitantes** entram com uma senha única de visitante (sem conta).
- **Administrador** (usuário `carlos`) usa o painel em `/painel/`: cadastra países, cidades,
  viagens e locais, envia fotos e vídeos em lote, escolhe capas e destaques, arquiva e restaura.
- Fotos e vídeos ficam no **Cloudinary** (pasta `europa/`), o banco no **Supabase**, o site no **Render**.
  Os três têm plano grátis.

## Rodar no computador

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # preencha DEBUG=True e CLOUDINARY_URL
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createcachetable
.venv/bin/python manage.py runserver
```

Testes: `.venv/bin/pytest`

## Importar fotos de uma pasta

```bash
.venv/bin/python manage.py importar_pasta ~/Imagens/viagemEuropa            # só simula
.venv/bin/python manage.py importar_pasta ~/Imagens/viagemEuropa --enviar   # envia ao Cloudinary
.venv/bin/python manage.py exportar_registros                               # atualiza dados_iniciais/midias_europa.json
```

O mapa pasta → país/cidade fica em `dados_iniciais/pastas.json`. Rodar de novo nunca duplica:
cada arquivo é reconhecido pelo resumo (MD5) do conteúdo. Vídeos (inclusive os `.mov` do iPhone)
são convertidos pelo Cloudinary para mp4 logo após o envio.

## Publicar de graça (Supabase + Render)

### 1. Banco no Supabase (supabase.com)

1. **New project** → nome `photosEuropa`, região **South America (São Paulo)**, crie uma senha
   forte para o banco e guarde-a.
2. Quando o projeto ficar pronto: botão **Connect** → aba **Connection string** → escolha
   **Session pooler** (porta 5432; o Render não usa a conexão "Direct", que é só IPv6).
3. Copie o endereço e troque `[YOUR-PASSWORD]` pela senha do passo 1. Esse é o `DATABASE_URL`.

### 2. Site no Render (render.com)

1. Entre com a conta do GitHub e dê acesso ao repositório `calberto/photosEuropa`.
2. **New → Blueprint** → escolha o repositório. O Render lê o `render.yaml` e cria o serviço
   `photoseuropa` no plano **Free**.
3. Preencha as variáveis pedidas:
   - `DATABASE_URL`: o endereço do Supabase.
   - `CLOUDINARY_URL`: o mesmo valor do `.env` local (`cloudinary://...`).
   - `PAINEL_SENHA`: senha da conta `carlos` do painel (8+ caracteres, letras e números).
   - `VISITANTE_SENHA`: senha que os amigos vão digitar (6+ caracteres).
4. **Apply**. Na primeira partida o site cria as tabelas, carrega as 7 cidades com todas as fotos
   (`dados_iniciais/midias_europa.json`) e cria as senhas. Depois, apague `PAINEL_SENHA` e
   `VISITANTE_SENHA` em *Environment* (as senhas continuam valendo; dá para trocar a de visitante
   pelo painel).
5. Endereço do site: `https://photoseuropa.onrender.com` (ou o que o Render mostrar).

### Limites dos planos grátis

- **Render Free**: o site "dorme" após 15 minutos sem visitas; a primeira visita depois disso
  leva cerca de 1 minuto para abrir. Nada se perde, porque fotos e banco ficam fora do Render.
- **Supabase Free**: até 2 projetos grátis por conta; o projeto é **pausado após 7 dias sem uso**
  e precisa ser reativado no painel do Supabase (botão *Restore*). Os dados não se perdem.
- **Cloudinary Free**: 25 créditos por mês (armazenamento + tráfego + conversões), compartilhados
  com a galeria da Keka.
