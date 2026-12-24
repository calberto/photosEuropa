// Foto ampliada, setas, teclado, toque e apresentação da página da cidade.
(function () {
  var fonte = document.getElementById("midias");
  var amp = document.querySelector(".ampliada");
  if (!fonte || !amp) return;
  var midias = JSON.parse(fonte.textContent);
  if (!midias.length) return;

  var palco = amp.querySelector(".palco");
  var titulo = amp.querySelector(".legenda strong");
  var info = amp.querySelector(".legenda .info");
  var descricao = amp.querySelector(".legenda p");
  var botaoPausa = amp.querySelector(".pausa");
  var parede = document.querySelector(".parede");
  var poucoMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var indice = 0, timer = null, origem = null;

  function limparPalco() {
    palco.querySelectorAll("img,video").forEach(function (el) {
      if (el.tagName === "VIDEO") el.pause();
      el.remove();
    });
  }

  function texto(el, valor) { el.textContent = valor || ""; }

  function mostrar(i) {
    indice = (i + midias.length) % midias.length;
    var m = midias[indice];
    limparPalco();
    var el;
    if (m.tipo === "video") {
      el = document.createElement("video");
      el.src = m.original; el.poster = m.grande; el.controls = true; el.playsInline = true;
      el.preload = "metadata";
      el.addEventListener("play", pausarApresentacao);
    } else {
      el = new Image();
      el.src = m.grande; el.alt = m.titulo;
    }
    palco.insertBefore(el, palco.firstChild);
    texto(titulo, m.titulo);
    info.innerHTML = "";
    if (m.data) { var d = document.createElement("span"); d.textContent = m.data; info.appendChild(d); }
    var n = document.createElement("span"); n.textContent = (indice + 1) + " de " + midias.length; info.appendChild(n);
    texto(descricao, m.descricao);
    descricao.hidden = !m.descricao;
  }

  // Enquanto a foto está ampliada, o resto da página fica inacessível ao teclado.
  var fundo = document.querySelectorAll("body > header, body > main");
  function travarFundo(travar) {
    fundo.forEach(function (el) { el.inert = travar; });
  }

  function abrir(i, apresentacao) {
    travarFundo(true);
    amp.hidden = false;
    amp.classList.toggle("apresentacao", !!apresentacao);
    amp.classList.add("aberta");
    document.body.style.overflow = "hidden";
    mostrar(i);
    amp.querySelector(".fechar").focus();
    botaoPausa.hidden = !apresentacao;
    if (apresentacao) iniciarApresentacao();
  }

  function iniciarApresentacao() {
    clearInterval(timer);
    timer = setInterval(function () { mostrar(indice + 1); }, 5000);
    botaoPausa.textContent = "❚❚"; botaoPausa.setAttribute("aria-label", "Pausar apresentação");
  }

  function pausarApresentacao() {
    if (!timer) return;
    clearInterval(timer); timer = null;
    botaoPausa.textContent = "▶"; botaoPausa.setAttribute("aria-label", "Continuar apresentação");
  }

  function fechar() {
    pausarApresentacao();
    limparPalco();
    amp.classList.remove("aberta");
    amp.hidden = true;
    travarFundo(false);
    document.body.style.overflow = "";
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    if (origem) origem.focus();
  }

  function navegar(passo) { pausarApresentacao(); mostrar(indice + passo); }

  parede.addEventListener("click", function (e) {
    var b = e.target.closest("button[data-i]");
    if (!b) return;
    origem = b;
    if (poucoMovimento) { abrir(+b.dataset.i); return; }
    b.classList.add("escolhida");            // destaque: a miniatura cresce...
    setTimeout(function () {                 // ...e então abre ampliada
      b.classList.remove("escolhida");
      abrir(+b.dataset.i);
    }, 280);
  });

  var botaoApresentacao = document.getElementById("ver-apresentacao");
  if (botaoApresentacao) botaoApresentacao.addEventListener("click", function () {
    origem = botaoApresentacao; abrir(0, true);
  });
  amp.querySelector(".fechar").addEventListener("click", fechar);
  amp.querySelector(".seta.ant").addEventListener("click", function () { navegar(-1); });
  amp.querySelector(".seta.prox").addEventListener("click", function () { navegar(1); });
  botaoPausa.addEventListener("click", function () { timer ? pausarApresentacao() : iniciarApresentacao(); });

  document.addEventListener("keydown", function (e) {
    if (!amp.classList.contains("aberta")) return;
    if (e.key === "Escape") fechar();
    else if (e.key === "ArrowLeft") navegar(-1);
    else if (e.key === "ArrowRight") navegar(1);
  });

  var toqueX = null;
  palco.addEventListener("touchstart", function (e) {
    // Arrastar na barra do vídeo é para avançar o vídeo, não para trocar de foto.
    toqueX = e.target.tagName === "VIDEO" ? null : e.touches[0].clientX;
  }, {passive: true});
  palco.addEventListener("touchend", function (e) {
    if (toqueX === null) return;
    var dx = e.changedTouches[0].clientX - toqueX;
    if (Math.abs(dx) > 50) navegar(dx < 0 ? 1 : -1);
    toqueX = null;
  });

  // Link direto para uma foto: /cidade/<slug>/#m<id>
  var alvo = /^#m(\d+)$/.exec(location.hash);
  if (alvo) {
    for (var i = 0; i < midias.length; i++) {
      if (String(midias[i].id) === alvo[1]) {
        origem = document.getElementById("m" + alvo[1]);
        abrir(i);
        break;
      }
    }
  }
})();
