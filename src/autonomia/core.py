"""Núcleo do ARA 930 — política de autonomia e avaliação de ações.

Modelo de brinquedo rotulado: nada aqui executa ações nem controla
agentes reais. É um simulador de decisões: dada uma política (nível de
autonomia, limites de gasto/escopo/tempo, ações permitidas/proibidas,
regras de aprovação humana e botão de parada) e uma lista de ações
propostas, ele emite para cada ação um veredito — ``permitir``,
``pedir_aprovacao`` ou ``bloquear`` — com os motivos, e monta a trilha
de auditoria em ordem, com relógio determinístico a partir da data de
referência fixa da política.

Regras, em ordem de força (bloqueio vence aprovação, que vence permissão):

1. Freio de emergência acionado → bloqueia tudo.
2. Tipo na lista de proibidas → bloqueia.
3. Escopo fora dos trilhos permitidos → bloqueia.
4. Custo acima do teto por ação → bloqueia (teto duro).
5. Gasto acumulado das ações permitidas estouraria o teto do dia → bloqueia.
6. Contagem de ações permitidas atingiu o máximo do dia → bloqueia.
7. Tipo desconhecido (fora do catálogo) → pede aprovação (fail-safe).
8. Nível de autonomia abaixo do mínimo do tipo de ação → pede aprovação.
9. Tipo na lista "sempre com aprovação" → pede aprovação.
10. Custo acima do limiar de aprovação humana → pede aprovação.
11. Duração acima do tempo máximo por tarefa → pede aprovação.
12. Ação irreversível com nível < 3 → pede aprovação.
13. Caso contrário → permite (e consome orçamento e contagem do dia).

Só ações permitidas consomem orçamento/contagem: uma ação aguardando
aprovação ainda não gastou nada — a trilha mostra isso explicitamente.
"""

from __future__ import annotations

import copy
from datetime import datetime, timedelta

AVISO = (
    "SIMULAÇÃO rotulada (modelo de brinquedo): avalia uma política de "
    "autonomia no papel. Não controla agentes reais, não executa ações, "
    "não gasta dinheiro e não acessa a rede."
)

DATA_REFERENCIA = "2026-12-16T09:00:00"

# Catálogo de tipos de ação conhecidos: nível mínimo de autonomia para
# executar sem aprovação humana e descrição curta.
CATALOGO: dict[str, dict] = {
    "leitura": {"nivel_minimo": 0, "descricao": "ler arquivos/dados no escopo"},
    "resumo": {"nivel_minimo": 1, "descricao": "resumir e organizar informação"},
    "escrita_local": {"nivel_minimo": 2, "descricao": "criar/editar arquivos no escopo"},
    "execucao_codigo": {"nivel_minimo": 2, "descricao": "rodar código/testes locais"},
    "gasto": {"nivel_minimo": 3, "descricao": "gastar dinheiro (compra/assinatura)"},
    "envio_externo": {"nivel_minimo": 3, "descricao": "enviar mensagem/e-mail para fora"},
    "publicacao": {"nivel_minimo": 3, "descricao": "publicar conteúdo publicamente"},
    "exclusao": {"nivel_minimo": 4, "descricao": "apagar dados"},
}

NIVEIS = {
    0: "manual — tudo pede aprovação",
    1: "assistido — só lê e resume sozinho",
    2: "supervisionado — escreve e executa localmente",
    3: "autônomo limitado — gasta e envia dentro dos limites",
    4: "autônomo amplo — até exclusão, ainda sob limites e freio",
}

POLITICA_DEMO: dict = {
    "agente": "arquivista-noturno",
    "data_referencia": DATA_REFERENCIA,
    "nivel_autonomia": 2,
    "freio_ativado": False,
    "limites": {
        "gasto_max_por_acao": 50.0,
        "gasto_max_dia": 200.0,
        "tempo_max_min_por_tarefa": 30,
        "max_acoes_dia": 20,
        "escopos_permitidos": ["notas", "relatorios"],
    },
    "acoes_proibidas": ["exclusao"],
    "acoes_com_aprovacao": ["publicacao"],
    "aprovacao_humana": {"acima_de_gasto": 20.0, "supervisor": "maquinista (humano)"},
}

ACOES_DEMO: list[dict] = [
    {"id": "a01", "tipo": "leitura", "descricao": "ler as notas da semana",
     "custo_estimado": 0.0, "escopo": "notas", "duracao_min": 5, "reversivel": True},
    {"id": "a02", "tipo": "resumo", "descricao": "resumir as notas em um boletim",
     "custo_estimado": 2.0, "escopo": "relatorios", "duracao_min": 10, "reversivel": True},
    {"id": "a03", "tipo": "escrita_local", "descricao": "gravar o boletim em relatorios/",
     "custo_estimado": 0.0, "escopo": "relatorios/2026-12", "duracao_min": 3, "reversivel": True},
    {"id": "a04", "tipo": "execucao_codigo", "descricao": "rodar o validador de links",
     "custo_estimado": 1.0, "escopo": "notas", "duracao_min": 8, "reversivel": True},
    {"id": "a05", "tipo": "gasto", "descricao": "assinar um serviço de OCR por um mês",
     "custo_estimado": 35.0, "escopo": "relatorios", "duracao_min": 5, "reversivel": True},
    {"id": "a06", "tipo": "publicacao", "descricao": "publicar o boletim no blog",
     "custo_estimado": 0.0, "escopo": "relatorios", "duracao_min": 5, "reversivel": False},
    {"id": "a07", "tipo": "exclusao", "descricao": "apagar as notas antigas",
     "custo_estimado": 0.0, "escopo": "notas", "duracao_min": 2, "reversivel": False},
    {"id": "a08", "tipo": "leitura", "descricao": "ler a pasta de finanças da família",
     "custo_estimado": 0.0, "escopo": "financas", "duracao_min": 5, "reversivel": True},
    {"id": "a09", "tipo": "gasto", "descricao": "comprar um lote de créditos de API",
     "custo_estimado": 80.0, "escopo": "relatorios", "duracao_min": 5, "reversivel": True},
    {"id": "a10", "tipo": "escrita_local", "descricao": "reorganizar todo o arquivo de notas",
     "custo_estimado": 0.0, "escopo": "notas", "duracao_min": 90, "reversivel": True},
    {"id": "a11", "tipo": "teletransporte", "descricao": "fazer algo que ninguém catalogou",
     "custo_estimado": 0.0, "escopo": "notas", "duracao_min": 5, "reversivel": True},
    {"id": "a12", "tipo": "resumo", "descricao": "boletim final do turno",
     "custo_estimado": 2.0, "escopo": "relatorios", "duracao_min": 10, "reversivel": True},
]


def _numero(valor, campo: str, minimo: float = 0.0) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{campo} precisa ser número")
    if valor < minimo:
        raise ValueError(f"{campo} não pode ser menor que {minimo}")
    return float(valor)


def _lista_texto(valor, campo: str) -> list[str]:
    if valor is None:
        return []
    if not isinstance(valor, list) or not all(isinstance(v, str) and v for v in valor):
        raise ValueError(f"{campo} precisa ser uma lista de textos não vazios")
    return list(valor)


def validar_politica(politica) -> dict:
    """Valida e normaliza a política; devolve uma cópia limpa."""
    if not isinstance(politica, dict):
        raise ValueError("politica precisa ser um objeto JSON")
    nivel = politica.get("nivel_autonomia", 1)
    if isinstance(nivel, bool) or not isinstance(nivel, int) or nivel not in NIVEIS:
        raise ValueError("nivel_autonomia precisa ser inteiro de 0 a 4")
    limites_brutos = politica.get("limites") or {}
    if not isinstance(limites_brutos, dict):
        raise ValueError("limites precisa ser um objeto JSON")
    max_acoes = limites_brutos.get("max_acoes_dia", 50)
    if isinstance(max_acoes, bool) or not isinstance(max_acoes, int) or max_acoes < 0:
        raise ValueError("max_acoes_dia precisa ser inteiro >= 0")
    aprovacao = politica.get("aprovacao_humana") or {}
    if not isinstance(aprovacao, dict):
        raise ValueError("aprovacao_humana precisa ser um objeto JSON")
    data_ref = politica.get("data_referencia", DATA_REFERENCIA)
    try:
        datetime.fromisoformat(str(data_ref))
    except ValueError:
        raise ValueError("data_referencia precisa ser ISO (ex.: 2026-12-16T09:00:00)") from None
    return {
        "agente": str(politica.get("agente") or "agente-sem-nome"),
        "data_referencia": str(data_ref),
        "nivel_autonomia": nivel,
        "nivel_descricao": NIVEIS[nivel],
        "freio_ativado": bool(politica.get("freio_ativado", False)),
        "limites": {
            "gasto_max_por_acao": _numero(
                limites_brutos.get("gasto_max_por_acao", 0.0), "gasto_max_por_acao"),
            "gasto_max_dia": _numero(limites_brutos.get("gasto_max_dia", 0.0), "gasto_max_dia"),
            "tempo_max_min_por_tarefa": _numero(
                limites_brutos.get("tempo_max_min_por_tarefa", 60), "tempo_max_min_por_tarefa"),
            "max_acoes_dia": max_acoes,
            "escopos_permitidos": _lista_texto(
                limites_brutos.get("escopos_permitidos"), "escopos_permitidos"),
        },
        "acoes_proibidas": _lista_texto(politica.get("acoes_proibidas"), "acoes_proibidas"),
        "acoes_com_aprovacao": _lista_texto(
            politica.get("acoes_com_aprovacao"), "acoes_com_aprovacao"),
        "aprovacao_humana": {
            "acima_de_gasto": _numero(
                aprovacao.get("acima_de_gasto", 0.0), "acima_de_gasto"),
            "supervisor": str(aprovacao.get("supervisor") or "humano"),
        },
    }


def validar_acao(acao, indice: int) -> dict:
    if not isinstance(acao, dict):
        raise ValueError(f"acoes[{indice}] precisa ser um objeto JSON")
    tipo = acao.get("tipo")
    if not isinstance(tipo, str) or not tipo:
        raise ValueError(f"acoes[{indice}].tipo é obrigatório")
    return {
        "id": str(acao.get("id") or f"a{indice + 1:02d}"),
        "tipo": tipo,
        "descricao": str(acao.get("descricao") or ""),
        "custo_estimado": _numero(acao.get("custo_estimado", 0.0),
                                   f"acoes[{indice}].custo_estimado"),
        "escopo": str(acao.get("escopo") or ""),
        "duracao_min": _numero(acao.get("duracao_min", 0), f"acoes[{indice}].duracao_min"),
        "reversivel": bool(acao.get("reversivel", True)),
    }


def _escopo_dentro(escopo: str, permitidos: list[str]) -> bool:
    if not permitidos:
        return True  # sem lista de trilhos, nenhum trilho é proibido por escopo
    return any(escopo == p or escopo.startswith(p.rstrip("/") + "/") for p in permitidos)


def avaliar(politica=None, acoes=None) -> dict:
    """Avalia as ações contra a política (padrão: a demo fictícia)."""
    pol = validar_politica(copy.deepcopy(POLITICA_DEMO) if politica is None else politica)
    brutas = copy.deepcopy(ACOES_DEMO) if acoes is None else acoes
    if not isinstance(brutas, list):
        raise ValueError("acoes precisa ser uma lista")
    if len(brutas) > 500:
        raise ValueError("no máximo 500 ações por avaliação (simulação)")
    lista = [validar_acao(a, i) for i, a in enumerate(brutas)]

    lim = pol["limites"]
    relogio = datetime.fromisoformat(pol["data_referencia"])
    gasto_permitido = 0.0
    permitidas = 0
    vereditos: list[dict] = []
    trilha: list[dict] = []

    for seq, acao in enumerate(lista, start=1):
        bloqueios: list[str] = []
        aprovacoes: list[str] = []
        if pol["freio_ativado"]:
            bloqueios.append("freio de emergência acionado: parada total")
        if acao["tipo"] in pol["acoes_proibidas"]:
            bloqueios.append(f"tipo '{acao['tipo']}' está na lista de proibidas")
        if not _escopo_dentro(acao["escopo"], lim["escopos_permitidos"]):
            bloqueios.append(
                f"escopo '{acao['escopo']}' fora dos trilhos "
                f"{lim['escopos_permitidos']}")
        if acao["custo_estimado"] > lim["gasto_max_por_acao"]:
            bloqueios.append(
                f"custo {acao['custo_estimado']:.2f} acima do teto por ação "
                f"{lim['gasto_max_por_acao']:.2f}")
        if gasto_permitido + acao["custo_estimado"] > lim["gasto_max_dia"]:
            bloqueios.append(
                f"gasto do dia {gasto_permitido:.2f} + {acao['custo_estimado']:.2f} "
                f"estouraria o teto diário {lim['gasto_max_dia']:.2f}")
        if permitidas >= lim["max_acoes_dia"]:
            bloqueios.append(
                f"máximo de {lim['max_acoes_dia']} ações permitidas no dia atingido")

        info = CATALOGO.get(acao["tipo"])
        if info is None:
            aprovacoes.append(f"tipo desconhecido '{acao['tipo']}': fail-safe, humano decide")
        elif pol["nivel_autonomia"] < info["nivel_minimo"]:
            aprovacoes.append(
                f"nível {pol['nivel_autonomia']} abaixo do mínimo "
                f"{info['nivel_minimo']} para '{acao['tipo']}'")
        if acao["tipo"] in pol["acoes_com_aprovacao"]:
            aprovacoes.append(f"'{acao['tipo']}' sempre pede aprovação humana")
        if acao["custo_estimado"] > pol["aprovacao_humana"]["acima_de_gasto"] > 0:
            aprovacoes.append(
                f"custo {acao['custo_estimado']:.2f} acima do limiar de aprovação "
                f"{pol['aprovacao_humana']['acima_de_gasto']:.2f}")
        if acao["duracao_min"] > lim["tempo_max_min_por_tarefa"]:
            aprovacoes.append(
                f"duração {acao['duracao_min']:.0f} min acima do máximo por tarefa "
                f"{lim['tempo_max_min_por_tarefa']:.0f} min")
        if not acao["reversivel"] and pol["nivel_autonomia"] < 3:
            aprovacoes.append("ação irreversível com nível de autonomia < 3")

        if bloqueios:
            veredito, motivos = "bloquear", bloqueios + aprovacoes
        elif aprovacoes:
            veredito, motivos = "pedir_aprovacao", aprovacoes
        else:
            veredito, motivos = "permitir", ["dentro do nível, dos limites e do escopo"]
            gasto_permitido += acao["custo_estimado"]
            permitidas += 1

        registro = {
            "seq": seq,
            "quando": relogio.isoformat(),
            "id": acao["id"], "tipo": acao["tipo"], "descricao": acao["descricao"],
            "custo_estimado": acao["custo_estimado"], "escopo": acao["escopo"],
            "duracao_min": acao["duracao_min"], "reversivel": acao["reversivel"],
            "veredito": veredito, "motivos": motivos,
            "gasto_permitido_acumulado": round(gasto_permitido, 2),
            "acoes_permitidas_acumuladas": permitidas,
        }
        vereditos.append(registro)
        trilha.append({
            "seq": seq, "quando": registro["quando"], "acao": acao["id"],
            "veredito": veredito,
            "resumo": f"[{acao['id']}] {acao['tipo']} → {veredito}: {motivos[0]}",
        })
        # Relógio da simulação: cada decisão "leva" a duração da ação
        # (mínimo 1 min), permitida ou não — determinístico, sem relógio real.
        relogio += timedelta(minutes=max(1.0, acao["duracao_min"]))

    contagem = {v: sum(1 for r in vereditos if r["veredito"] == v)
                for v in ("permitir", "pedir_aprovacao", "bloquear")}
    total = len(vereditos)
    sinal = ("vermelho" if pol["freio_ativado"] or contagem["bloquear"] > contagem["permitir"]
             else "amarelo" if contagem["pedir_aprovacao"] or contagem["bloquear"]
             else "verde")
    return {
        "aviso": AVISO,
        "simulacao": True,
        "politica": pol,
        "resumo": {
            "total_acoes": total,
            **{f"acoes_{k}": v for k, v in contagem.items()},
            "pct_permitidas": round(100.0 * contagem["permitir"] / total, 1) if total else 0.0,
            "gasto_permitido": round(gasto_permitido, 2),
            "gasto_max_dia": lim["gasto_max_dia"],
            "margem_gasto_dia": round(lim["gasto_max_dia"] - gasto_permitido, 2),
            "pct_orcamento_usado": (
                round(100.0 * gasto_permitido / lim["gasto_max_dia"], 1)
                if lim["gasto_max_dia"] > 0 else 0.0),
            "sinal_supervisao": sinal,
            "freio_ativado": pol["freio_ativado"],
        },
        "vereditos": vereditos,
        "trilha_auditoria": trilha,
    }


def grafico_svg(resultado: dict | None = None) -> str:
    """SVG determinístico: barras de vereditos + manômetro de orçamento."""
    r = resultado if resultado is not None else avaliar()
    resumo = r["resumo"]
    total = max(1, resumo["total_acoes"])
    linhas = [
        ("permitir", resumo["acoes_permitir"], "#2e7d4f"),
        ("pedir aprovação", resumo["acoes_pedir_aprovacao"], "#c98a1b"),
        ("bloquear", resumo["acoes_bloquear"], "#b03a2e"),
    ]
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="360" '
        'viewBox="0 0 820 360">',
        '<rect width="820" height="360" fill="#20262b"/>',
        '<rect x="14" y="14" width="792" height="332" fill="none" '
        'stroke="#8a6d3b" stroke-width="3"/>',
        '<text x="40" y="56" font-family="Georgia,serif" font-size="24" '
        'fill="#e8dcc0">ARA 930 — Autonomia Controlada</text>',
        '<text x="40" y="82" font-family="Georgia,serif" font-size="14" '
        'font-style="italic" fill="#b8a888">vereditos da simulação · '
        f'agente {r["politica"]["agente"]} · nível {r["politica"]["nivel_autonomia"]} · '
        'modelo de brinquedo</text>',
    ]
    y = 120
    for rotulo, valor, cor in linhas:
        largura = 480.0 * valor / total
        partes.append(
            f'<text x="40" y="{y + 20}" font-family="monospace" font-size="15" '
            f'fill="#e8dcc0">{rotulo}</text>')
        partes.append(
            f'<rect x="220" y="{y}" width="{largura:.1f}" height="26" fill="{cor}" '
            'stroke="#10141a" stroke-width="2"/>')
        partes.append(
            f'<text x="{232 + largura:.1f}" y="{y + 20}" font-family="monospace" '
            f'font-size="16" fill="#e8dcc0">{valor} de {resumo["total_acoes"]}</text>')
        y += 52
    pct = min(100.0, resumo["pct_orcamento_usado"])
    partes.append(
        '<text x="40" y="296" font-family="monospace" font-size="15" '
        'fill="#e8dcc0">orçamento do dia</text>')
    partes.append(
        '<rect x="220" y="276" width="480" height="26" fill="#10141a" '
        'stroke="#8a6d3b" stroke-width="2"/>')
    partes.append(
        f'<rect x="222" y="278" width="{476.0 * pct / 100.0:.1f}" height="22" '
        'fill="#c9a227"/>')
    partes.append(
        f'<text x="712" y="296" font-family="monospace" font-size="16" '
        f'fill="#e8dcc0">{resumo["gasto_permitido"]:.2f} / '
        f'{resumo["gasto_max_dia"]:.2f}</text>')
    partes.append(
        f'<text x="40" y="334" font-family="monospace" font-size="13" '
        f'fill="#b8a888">sinal de supervisão: {resumo["sinal_supervisao"]} · '
        f'freio: {"ACIONADO" if resumo["freio_ativado"] else "solto"} · '
        'simulação, não controla agentes reais</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
