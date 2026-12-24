// Troca suave das fotos em destaque na capa do Início (a cada 6 s).
(function () {
  var fotos = document.querySelectorAll(".capa img");
  if (fotos.length < 2) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var atual = 0;
  setInterval(function () {
    fotos[atual].classList.remove("ativa");
    atual = (atual + 1) % fotos.length;
    fotos[atual].removeAttribute("loading");
    fotos[atual].classList.add("ativa");
  }, 6000);
})();
