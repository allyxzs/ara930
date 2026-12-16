"""Página web do ARA 930: cabine de locomotiva.

Objeto, não esqueleto: janela frontal com trilhos convergindo, painel
de aço rebitado, três manômetros redondos (orçamento, ações, nível),
sinal de supervisão tipo semáforo ferroviário, alavanca de freio
GRANDE e vermelha que se puxa para acionar a parada total, e a trilha
de auditoria como fita de telégrafo impressa. Tudo CSS/SVG/JS inline,
fontes do sistema, zero CDN — funciona offline em 127.0.0.1:9300.
"""

PAGINA_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 930 — Autonomia Controlada · cabine</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#14181c; color:#e8dcc0;
         font-family: Georgia, 'Times New Roman', serif; }
  .cabine { max-width: 1080px; margin: 0 auto; padding: 18px 16px 40px; }
  .placa { text-align:center; border:3px double #8a6d3b; background:#20262b;
           padding:10px 14px 8px; margin-bottom:14px; }
  .placa h1 { margin:2px 0; font-size:30px; letter-spacing:2px; color:#e8dcc0; }
  .placa p { margin:2px 0 6px; font-style:italic; color:#b8a888; }
  .aviso { background:#3a2c14; border:1px solid #c98a1b; color:#f0d9a0;
           padding:8px 12px; font-size:14px; margin-bottom:14px; }
  /* janela frontal da cabine */
  .janela { position:relative; height:210px; overflow:hidden;
            border:10px solid #2c343b; border-radius:90px 90px 8px 8px;
            background:linear-gradient(#9db8c4 0%, #cfd8c8 55%, #6d7a5a 56%, #4c5a3e 100%); }
  .janela .sol { position:absolute; top:26px; right:90px; width:44px; height:44px;
                 border-radius:50%; background:#f2d98c; }
  .trilhos { position:absolute; left:50%; bottom:0; width:340px; height:120px;
             transform:translateX(-50%);
             background:
               linear-gradient(84deg, transparent 46%, #d8d8d8 47%, #888 48%, transparent 49%),
               linear-gradient(-84deg, transparent 46%, #d8d8d8 47%, #888 48%, transparent 49%); }
  .dormentes { position:absolute; left:50%; bottom:0; width:340px; height:120px;
               transform:translateX(-50%);
               background:repeating-linear-gradient(to top, rgba(60,44,28,.85) 0 7px, transparent 7px 22px);
               clip-path: polygon(38% 0, 62% 0, 100% 100%, 0 100%); }
  .janela .legenda { position:absolute; left:14px; bottom:8px; color:#20262b;
                     font-family:monospace; font-size:13px; background:rgba(232,220,192,.85);
                     padding:2px 8px; }
  /* painel de aço rebitado */
  .painel { margin-top:14px; background:#232a30; border:3px solid #39434c;
            padding:16px; position:relative;
            background-image: radial-gradient(circle at 12px 12px, #4a565f 3px, transparent 4px),
                              radial-gradient(circle at calc(100% - 12px) 12px, #4a565f 3px, transparent 4px),
                              radial-gradient(circle at 12px calc(100% - 12px), #4a565f 3px, transparent 4px),
                              radial-gradient(circle at calc(100% - 12px) calc(100% - 12px), #4a565f 3px, transparent 4px);
            background-repeat:no-repeat; }
  .fileira { display:flex; gap:18px; flex-wrap:wrap; align-items:stretch; }
  .manometros { display:flex; gap:14px; flex-wrap:wrap; }
  figure.manometro { margin:0; text-align:center; }
  figure.manometro figcaption { font-family:monospace; font-size:12px; color:#b8a888;
                                margin-top:2px; }
  /* sinal de supervisão */
  .sinal { background:#10141a; border:3px solid #39434c; border-radius:14px;
           padding:10px 12px; text-align:center; min-width:104px; }
  .sinal .lampada { width:40px; height:40px; border-radius:50%; margin:6px auto;
                    background:#2c343b; border:3px solid #000; }
  .sinal .lampada.vermelho { background:#d8402e; box-shadow:0 0 18px #d8402e; }
  .sinal .lampada.amarelo  { background:#e8a81c; box-shadow:0 0 18px #e8a81c; }
  .sinal .lampada.verde    { background:#35a35c; box-shadow:0 0 18px #35a35c; }
  .sinal .rotulo { font-family:monospace; font-size:11px; color:#b8a888; }
  /* alavanca de freio */
  .freio { flex:1; min-width:230px; text-align:center; }
  .freio .trilho { position:relative; height:170px; width:64px; margin:0 auto;
                   background:#10141a; border:3px solid #39434c; border-radius:10px; }
  .freio .haste { position:absolute; left:50%; bottom:14px; width:14px; height:120px;
                  margin-left:-7px; background:#8a929a; border-radius:6px;
                  transform-origin:50% 100%; transform:rotate(-24deg);
                  transition:transform .45s ease; }
  .freio.acionado .haste { transform:rotate(24deg); }
  .freio .bola { position:absolute; top:-24px; left:50%; width:46px; height:46px;
                 margin-left:-23px; border-radius:50%; background:#b03a2e;
                 border:3px solid #6e1f16; cursor:pointer; }
  .freio button { margin-top:10px; background:#b03a2e; color:#fff; border:2px solid #6e1f16;
                  font-family:Georgia,serif; font-size:16px; padding:9px 18px;
                  cursor:pointer; border-radius:6px; }
  .freio.acionado button { background:#2e7d4f; border-color:#17402a; }
  .freio .estado { font-family:monospace; font-size:13px; margin-top:6px; color:#b8a888; }
  /* controles da política */
  .controles { display:flex; gap:14px; flex-wrap:wrap; margin-top:16px;
               border-top:1px dashed #4a565f; padding-top:14px; }
  .controles label { font-family:monospace; font-size:13px; color:#b8a888;
                     display:flex; flex-direction:column; gap:4px; }
  .controles input, .controles select { background:#10141a; color:#e8dcc0;
    border:1px solid #4a565f; padding:7px 9px; font-family:monospace; font-size:15px; }
  .controles button { align-self:flex-end; background:#8a6d3b; color:#14181c;
    border:2px solid #5e451f; font-family:Georgia,serif; font-size:16px;
    padding:8px 20px; cursor:pointer; border-radius:6px; }
  .resumo { font-family:monospace; font-size:15px; margin:14px 0 4px; }
  .resumo b.permitir { color:#5fc98a; } .resumo b.pedir_aprovacao { color:#e8a81c; }
  .resumo b.bloquear { color:#e0655a; }
  /* fita de telégrafo = trilha de auditoria */
  .fita { margin-top:10px; background:#efe6cc; color:#33302a; padding:14px 18px;
          font-family:'Courier New', monospace; font-size:14px; line-height:1.55;
          border-left:14px dotted #cbbd97; border-right:14px dotted #cbbd97; }
  .fita h2 { font-size:15px; letter-spacing:2px; margin:0 0 8px; }
  .fita .linha { white-space:pre-wrap; word-break:break-word; }
  .fita .v-permitir { color:#1e6b3e; font-weight:bold; }
  .fita .v-pedir_aprovacao { color:#9a6a08; font-weight:bold; }
  .fita .v-bloquear { color:#a02c20; font-weight:bold; }
  footer { text-align:center; color:#8a7f66; font-size:13px; margin-top:18px;
           font-family:monospace; }
</style>
</head>
<body>
<div class="cabine">
  <div class="placa">
    <h1>ARA 930 — AUTONOMIA CONTROLADA</h1>
    <p>Agentes autônomos com limites, supervisão e freio — da cabine, quem manda é o maquinista.</p>
  </div>
  <div class="aviso"><strong>Simulação rotulada (modelo de brinquedo):</strong>
    esta cabine avalia uma política de autonomia no papel. Não controla agentes
    reais, não executa ações e não gasta dinheiro. Puxe o freio e veja tudo parar.</div>

  <div class="janela" aria-hidden="true">
    <div class="sol"></div><div class="dormentes"></div><div class="trilhos"></div>
    <div class="legenda" id="legenda-janela">trilhos permitidos: notas · relatorios</div>
  </div>

  <div class="painel">
    <div class="fileira">
      <div class="manometros">
        <figure class="manometro"><svg id="m-orcamento" width="150" height="150" viewBox="0 0 150 150"></svg>
          <figcaption>ORÇAMENTO DO DIA</figcaption></figure>
        <figure class="manometro"><svg id="m-acoes" width="150" height="150" viewBox="0 0 150 150"></svg>
          <figcaption>AÇÕES PERMITIDAS</figcaption></figure>
        <figure class="manometro"><svg id="m-nivel" width="150" height="150" viewBox="0 0 150 150"></svg>
          <figcaption>NÍVEL DE AUTONOMIA</figcaption></figure>
      </div>
      <div class="sinal" aria-label="sinal de supervisão">
        <div class="rotulo">SUPERVISÃO</div>
        <div class="lampada" id="lamp-vermelho"></div>
        <div class="lampada" id="lamp-amarelo"></div>
        <div class="lampada" id="lamp-verde"></div>
        <div class="rotulo" id="sinal-texto">—</div>
      </div>
      <div class="freio" id="freio">
        <div class="trilho"><div class="haste"><div class="bola" id="bola-freio"
             title="puxe o freio"></div></div></div>
        <button id="botao-freio" type="button">PUXAR O FREIO</button>
        <div class="estado" id="estado-freio">freio solto — agente pode andar nos trilhos</div>
      </div>
    </div>

    <form class="controles" id="controles">
      <label>nível de autonomia
        <select id="nivel">
          <option value="0">0 · manual</option>
          <option value="1">1 · assistido</option>
          <option value="2" selected>2 · supervisionado</option>
          <option value="3">3 · autônomo limitado</option>
          <option value="4">4 · autônomo amplo</option>
        </select></label>
      <label>teto por ação <input id="teto-acao" type="number" min="0" step="1" value="50"></label>
      <label>teto do dia <input id="teto-dia" type="number" min="0" step="1" value="200"></label>
      <label>aprovação acima de <input id="limiar" type="number" min="0" step="1" value="20"></label>
      <button type="submit">Avaliar o turno</button>
    </form>
    <p class="resumo" id="resumo">carregando o turno da demo…</p>
  </div>

  <div class="fita">
    <h2>— FITA DE AUDITORIA · turno simulado de 2026-12-16 —</h2>
    <div id="trilha"></div>
  </div>
  <footer>ARA 930 · só nesta máquina · 127.0.0.1:9300 · simulação, sem rede, sem telemetria</footer>
</div>

<script>
"use strict";
let freioAtivado = false;
let politicaDemo = null, acoesDemo = null;

function manometro(id, fracao, textoCentro, cor) {
  const svg = document.getElementById(id);
  const ang = -120 + 240 * Math.max(0, Math.min(1, fracao));
  let marcas = "";
  for (let i = 0; i <= 10; i++) {
    const a = (-120 + i * 24) * Math.PI / 180;
    const x1 = 75 + 56 * Math.sin(a), y1 = 75 - 56 * Math.cos(a);
    const x2 = 75 + 64 * Math.sin(a), y2 = 75 - 64 * Math.cos(a);
    marcas += '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) +
              '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) +
              '" stroke="#5e451f" stroke-width="2"/>';
  }
  const a = ang * Math.PI / 180;
  svg.innerHTML =
    '<circle cx="75" cy="75" r="71" fill="#8a6d3b" stroke="#4a3a1a" stroke-width="3"/>' +
    '<circle cx="75" cy="75" r="62" fill="#f4ead2" stroke="#c9b48a" stroke-width="2"/>' +
    marcas +
    '<line x1="75" y1="75" x2="' + (75 + 50 * Math.sin(a)).toFixed(1) +
    '" y2="' + (75 - 50 * Math.cos(a)).toFixed(1) + '" stroke="' + cor +
    '" stroke-width="5" stroke-linecap="round"/>' +
    '<circle cx="75" cy="75" r="8" fill="#5e451f"/>' +
    '<text x="75" y="112" text-anchor="middle" font-family="monospace" ' +
    'font-size="13" fill="#5e451f">' + textoCentro + '</text>';
}

function mostrar(r) {
  const res = r.resumo, pol = r.politica;
  manometro("m-orcamento", res.pct_orcamento_usado / 100,
            res.gasto_permitido.toFixed(2) + " / " + res.gasto_max_dia.toFixed(0), "#b03a2e");
  manometro("m-acoes", res.total_acoes ? res.acoes_permitir / res.total_acoes : 0,
            res.acoes_permitir + " de " + res.total_acoes, "#2e7d4f");
  manometro("m-nivel", pol.nivel_autonomia / 4, "nível " + pol.nivel_autonomia, "#8a6d3b");
  ["vermelho", "amarelo", "verde"].forEach(function (cor) {
    document.getElementById("lamp-" + cor).className =
      "lampada" + (res.sinal_supervisao === cor ? " " + cor : "");
  });
  document.getElementById("sinal-texto").textContent =
    res.sinal_supervisao.toUpperCase() + " · " + pol.aprovacao_humana.supervisor;
  document.getElementById("legenda-janela").textContent =
    "trilhos permitidos: " + (pol.limites.escopos_permitidos.join(" · ") || "(sem restrição)");
  document.getElementById("resumo").innerHTML =
    "turno de <b>" + pol.agente + "</b>: " +
    '<b class="permitir">' + res.acoes_permitir + " permitir</b> · " +
    '<b class="pedir_aprovacao">' + res.acoes_pedir_aprovacao + " pedir aprovação</b> · " +
    '<b class="bloquear">' + res.acoes_bloquear + " bloquear</b>" +
    " · gasto permitido " + res.gasto_permitido.toFixed(2) +
    " (margem " + res.margem_gasto_dia.toFixed(2) + ")";
  document.getElementById("trilha").innerHTML = r.vereditos.map(function (v) {
    return '<div class="linha">' + v.quando.slice(11, 16) + " [" + v.id + "] " +
      v.tipo + " · " + v.descricao + ' → <span class="v-' + v.veredito + '">' +
      v.veredito.replace("_", " ") + "</span> — " + v.motivos.join("; ") + "</div>";
  }).join("");
}

async function avaliar() {
  if (!politicaDemo) return;
  const pol = JSON.parse(JSON.stringify(politicaDemo));
  pol.nivel_autonomia = Number(document.getElementById("nivel").value);
  pol.limites.gasto_max_por_acao = Number(document.getElementById("teto-acao").value);
  pol.limites.gasto_max_dia = Number(document.getElementById("teto-dia").value);
  pol.aprovacao_humana.acima_de_gasto = Number(document.getElementById("limiar").value);
  pol.freio_ativado = freioAtivado;
  const resp = await fetch("/api/avaliar", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({politica: pol, acoes: acoesDemo})
  });
  mostrar(await resp.json());
}

function alternarFreio() {
  freioAtivado = !freioAtivado;
  document.getElementById("freio").classList.toggle("acionado", freioAtivado);
  document.getElementById("botao-freio").textContent =
    freioAtivado ? "SOLTAR O FREIO" : "PUXAR O FREIO";
  document.getElementById("estado-freio").textContent = freioAtivado
    ? "FREIO ACIONADO — parada total, tudo bloqueado"
    : "freio solto — agente pode andar nos trilhos";
  avaliar();
}
document.getElementById("botao-freio").addEventListener("click", alternarFreio);
document.getElementById("bola-freio").addEventListener("click", alternarFreio);
document.getElementById("controles").addEventListener("submit", function (e) {
  e.preventDefault(); avaliar();
});

fetch("/api/demo").then(r => r.json()).then(function (r) {
  politicaDemo = r.politica;
  // a demo devolve os vereditos; as ações originais vêm reconstruídas deles
  acoesDemo = r.vereditos.map(function (v) {
    return {id: v.id, tipo: v.tipo, descricao: v.descricao,
            custo_estimado: v.custo_estimado, escopo: v.escopo,
            duracao_min: v.duracao_min, reversivel: v.reversivel};
  });
  mostrar(r);
});
</script>
</body>
</html>
"""
