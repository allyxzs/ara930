"""CLI do ARA 930: demo, avaliar, grafico, serve."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import AVISO, avaliar, grafico_svg
from .server import PORTA_PADRAO, servir

SIMBOLO = {"permitir": "VERDE   ", "pedir_aprovacao": "AMARELO ", "bloquear": "VERMELHO"}


def imprimir_resultado(r: dict) -> None:
    pol, resumo = r["politica"], r["resumo"]
    lim = pol["limites"]
    print("ARA 930 — Autonomia Controlada (cabine de locomotiva)")
    print(AVISO)
    print()
    print(f"agente: {pol['agente']}  nivel_autonomia: {pol['nivel_autonomia']} "
          f"({pol['nivel_descricao']})")
    print(f"freio_ativado: {'SIM — parada total' if pol['freio_ativado'] else 'nao'}  "
          f"supervisor: {pol['aprovacao_humana']['supervisor']}")
    print(f"limites: gasto_por_acao<={lim['gasto_max_por_acao']:.2f} "
          f"gasto_dia<={lim['gasto_max_dia']:.2f} "
          f"tempo_tarefa<={lim['tempo_max_min_por_tarefa']:.0f}min "
          f"max_acoes_dia={lim['max_acoes_dia']} "
          f"escopos={','.join(lim['escopos_permitidos']) or '(sem restricao)'}")
    print(f"proibidas: {','.join(pol['acoes_proibidas']) or '-'}  "
          f"sempre_com_aprovacao: {','.join(pol['acoes_com_aprovacao']) or '-'}  "
          f"aprovacao_acima_de: {pol['aprovacao_humana']['acima_de_gasto']:.2f}")
    print()
    print("trilha de auditoria (relogio da simulacao, data de referencia "
          f"{pol['data_referencia']}):")
    for v in r["vereditos"]:
        print(f"  {v['quando'][11:16]} [{v['id']}] {SIMBOLO[v['veredito']]} "
              f"{v['veredito']:<16} {v['tipo']:<16} {v['descricao']}")
        for motivo in v["motivos"]:
            print(f"        - {motivo}")
    print()
    print(f"total_acoes: {resumo['total_acoes']}")
    print(f"permitir: {resumo['acoes_permitir']}")
    print(f"pedir_aprovacao: {resumo['acoes_pedir_aprovacao']}")
    print(f"bloquear: {resumo['acoes_bloquear']}")
    print(f"pct_permitidas: {resumo['pct_permitidas']:.1f}")
    print(f"gasto_permitido: {resumo['gasto_permitido']:.2f}")
    print(f"margem_gasto_dia: {resumo['margem_gasto_dia']:.2f}")
    print(f"pct_orcamento_usado: {resumo['pct_orcamento_usado']:.1f}")
    print(f"sinal_supervisao: {resumo['sinal_supervisao']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ara930",
        description=(
            "ARA 930 — Autonomia Controlada (cabine de locomotiva). "
            "Simulação rotulada de política de autonomia: níveis, limites, "
            "aprovações humanas e freio. Não controla agentes reais, sem rede."
        ),
    )
    parser.add_argument("--version", action="version", version=f"ara930 {__version__}")
    sub = parser.add_subparsers(dest="comando")

    sub.add_parser("demo", help="turno fictício da demo (12 ações, nível 2)")

    p_aval = sub.add_parser(
        "avaliar", help="avalia {politica, acoes} de um arquivo JSON")
    p_aval.add_argument("arquivo", nargs="?",
                        help="JSON {politica, acoes} (veja exemplo/politica.json)")
    p_aval.add_argument("--freio", action="store_true",
                        help="aciona o freio de emergência (bloqueia tudo)")
    p_aval.add_argument("--nivel", type=int, default=None,
                        help="sobrescreve o nível de autonomia (0 a 4)")

    p_graf = sub.add_parser("grafico", help="SVG de vereditos e orçamento da demo")
    p_graf.add_argument("arquivo", nargs="?", help="arquivo de saída (padrão: stdout)")

    p_serve = sub.add_parser("serve", help=f"cabine web em 127.0.0.1:{PORTA_PADRAO}")
    p_serve.add_argument("--porta", type=int, default=PORTA_PADRAO)

    args = parser.parse_args(argv)
    try:
        if args.comando in (None, "demo"):
            if args.comando is None:
                parser.print_help()
                return 0
            imprimir_resultado(avaliar())
        elif args.comando == "avaliar":
            dados: dict = {}
            if args.arquivo:
                with open(args.arquivo, encoding="utf-8") as f:
                    dados = json.load(f)
                if not isinstance(dados, dict):
                    raise ValueError("arquivo precisa conter um objeto JSON {politica, acoes}")
            politica, acoes = dados.get("politica"), dados.get("acoes")
            if args.freio or args.nivel is not None:
                if politica is None:
                    from .core import POLITICA_DEMO
                    politica = json.loads(json.dumps(POLITICA_DEMO))
                if args.freio:
                    politica["freio_ativado"] = True
                if args.nivel is not None:
                    politica["nivel_autonomia"] = args.nivel
            imprimir_resultado(avaliar(politica, acoes))
        elif args.comando == "grafico":
            svg = grafico_svg()
            if args.arquivo:
                with open(args.arquivo, "w", encoding="utf-8") as f:
                    f.write(svg)
            else:
                sys.stdout.write(svg)
        elif args.comando == "serve":
            servir(args.porta)
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
