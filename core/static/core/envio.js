// Envio em lote: cada arquivo vai direto do navegador ao Cloudinary e depois é registrado no servidor.
(function () {
  var form = document.getElementById("form-envio");
  if (!form) return;
  var LIMITE = {foto: 10 * 1024 * 1024, video: 100 * 1024 * 1024};
  var SIMULTANEOS = 3;
  var csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
  var fila = document.getElementById("fila");
  var resumo = document.getElementById("resumo");
  var selCidade = document.getElementById("cidade");
  var selLocal = document.getElementById("local");

  // Só mostra os locais da cidade escolhida.
  function filtrarLocais() {
    Array.prototype.forEach.call(selLocal.options, function (op) {
      if (!op.value) return;
      op.hidden = op.dataset.cidade !== selCidade.value;
      if (op.hidden && op.selected) selLocal.value = "";
    });
  }
  selCidade.addEventListener("change", filtrarLocais);
  filtrarLocais();

  function postJSON(url, corpo) {
    return fetch(url, {
      method: "POST",
      headers: {"X-CSRFToken": csrf, "Content-Type": "application/json"},
      body: corpo ? JSON.stringify(corpo) : undefined,
      credentials: "same-origin"
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (dados) {
        if (!r.ok) throw new Error(dados.erro || "Algo deu errado. Tente de novo.");
        return dados;
      });
    });
  }

  function linha(arquivo) {
    var li = document.createElement("li");
    var nome = document.createElement("div"); nome.textContent = arquivo.name;
    var barra = document.createElement("progress"); barra.max = 100; barra.value = 0;
    var estado = document.createElement("div"); estado.className = "estado"; estado.textContent = "Na fila";
    li.append(nome, barra, estado);
    fila.appendChild(li);
    return {barra: barra, estado: estado, li: li};
  }

  function enviarAoCloudinary(arquivo, assinatura, ui) {
    return new Promise(function (resolve, reject) {
      var dados = new FormData();
      dados.append("file", arquivo);
      ["api_key", "timestamp", "public_id", "media_metadata", "signature"].forEach(function (k) {
        dados.append(k, assinatura[k]);
      });
      var xhr = new XMLHttpRequest();
      xhr.open("POST", "https://api.cloudinary.com/v1_1/" + encodeURIComponent(assinatura.cloud_name) + "/auto/upload");
      xhr.upload.onprogress = function (e) { if (e.lengthComputable) ui.barra.value = Math.round(e.loaded / e.total * 95); };
      xhr.onload = function () {
        var r = {};
        try { r = JSON.parse(xhr.responseText); } catch (e) { /* resposta vazia */ }
        if (xhr.status >= 200 && xhr.status < 300) resolve(r);
        else reject(new Error((r.error && r.error.message) ? "O Cloudinary recusou: " + r.error.message : "O envio falhou. Confira a internet e tente de novo."));
      };
      xhr.onerror = function () { reject(new Error("Sem conexão. Confira a internet e tente de novo.")); };
      xhr.send(dados);
    });
  }

  function processar(arquivo, ui, escolhas) {
    var tipo = arquivo.type.indexOf("video/") === 0 ? "video" : "foto";
    if (arquivo.size > LIMITE[tipo]) {
      return Promise.reject(new Error(tipo === "video" ? "Vídeo grande demais (máximo 100 MB)." : "Foto grande demais (máximo 10 MB)."));
    }
    ui.estado.textContent = "Enviando…";
    return postJSON(form.dataset.assinatura)
      .then(function (assinatura) { return enviarAoCloudinary(arquivo, assinatura, ui); })
      .then(function (resposta) {
        ui.estado.textContent = "Registrando…";
        return postJSON(form.dataset.registrar, {
          cidade: escolhas.cidade, viagem: escolhas.viagem, local: escolhas.local, resposta: resposta
        });
      });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var arquivos = Array.prototype.slice.call(document.getElementById("arquivos").files);
    if (!selCidade.value || !arquivos.length) { form.reportValidity(); return; }
    var escolhas = {cidade: selCidade.value, viagem: document.getElementById("viagem").value, local: selLocal.value};
    var botao = form.querySelector("button[type=submit]");
    botao.disabled = true;
    resumo.hidden = true;
    fila.innerHTML = "";
    var tarefas = arquivos.map(function (a) { return {arquivo: a, ui: linha(a)}; });
    var ok = 0, problemas = 0, proximo = 0;

    function trabalhar() {
      if (proximo >= tarefas.length) return Promise.resolve();
      var t = tarefas[proximo++];
      return processar(t.arquivo, t.ui, escolhas).then(function () {
        ok++; t.ui.barra.value = 100; t.ui.estado.textContent = "Pronto!";
      }, function (erro) {
        problemas++; t.ui.estado.textContent = erro.message; t.ui.estado.classList.add("erro");
      }).then(trabalhar);
    }

    var trabalhadores = [];
    for (var i = 0; i < Math.min(SIMULTANEOS, tarefas.length); i++) trabalhadores.push(trabalhar());
    Promise.all(trabalhadores).then(function () {
      botao.disabled = false;
      resumo.hidden = false;
      resumo.className = "aviso " + (problemas ? "erro" : "sucesso");
      resumo.textContent = ok + " enviada" + (ok === 1 ? "" : "s") + (problemas ? ", " + problemas + " com problema (veja abaixo)." : ". ");
      var link = document.createElement("a");
      link.href = "/painel/cidades/" + escolhas.cidade + "/";
      link.textContent = "Ver a cidade";
      resumo.appendChild(document.createTextNode(" "));
      resumo.appendChild(link);
      document.getElementById("arquivos").value = "";
    });
  });
})();
