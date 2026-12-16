"""Testes do ARA 930: núcleo, demo/grafico determinísticos e servidor."""

import copy
import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from autonomia.core import (  # noqa: E402
    ACOES_DEMO,
    POLITICA_DEMO,
    avaliar,
    grafico_svg,
)
from autonomia.server import criar_servidor  # noqa: E402


def politica(**mudancas):
    pol = copy.deepcopy(POLITICA_DEMO)
    pol.update(mudancas)
    return pol


def acao(tipo="leitura", **mudancas):
    base = {"id": "t1", "tipo": tipo, "descricao": "teste", "custo_estimado": 0.0,
            "escopo": "notas", "duracao_min": 5, "reversivel": True}
    base.update(mudancas)
    return base


class TestDemo(unittest.TestCase):
    def test_valores_fixos_da_demo(self):
        r = avaliar()
        self.assertEqual(r["resumo"]["total_acoes"], 12)
        self.assertEqual(r["resumo"]["acoes_permitir"], 5)
        self.assertEqual(r["resumo"]["acoes_pedir_aprovacao"], 4)
        self.assertEqual(r["resumo"]["acoes_bloquear"], 3)
        self.assertEqual(r["resumo"]["gasto_permitido"], 5.00)
        self.assertEqual(r["resumo"]["margem_gasto_dia"], 195.00)
        self.assertEqual(r["resumo"]["sinal_supervisao"], "amarelo")
        self.assertTrue(r["simulacao"])

    def test_demo_deterministica(self):
        self.assertEqual(avaliar(), avaliar())
        self.assertEqual(json.dumps(avaliar(), sort_keys=True),
                         json.dumps(avaliar(), sort_keys=True))

    def test_trilha_auditoria_ordenada_e_com_relogio_fixo(self):
        r = avaliar()
        self.assertEqual([t["seq"] for t in r["trilha_auditoria"]], list(range(1, 13)))
        self.assertEqual(r["trilha_auditoria"][0]["quando"], "2026-12-16T09:00:00")
        self.assertIn("permitir", r["trilha_auditoria"][0]["resumo"])

    def test_grafico_deterministico(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        svg = grafico_svg()
        self.assertIn("ARA 930", svg)
        self.assertIn("5 de 12", svg)


class TestRegras(unittest.TestCase):
    def test_freio_bloqueia_tudo(self):
        r = avaliar(politica(freio_ativado=True), copy.deepcopy(ACOES_DEMO))
        self.assertEqual(r["resumo"]["acoes_bloquear"], 12)
        self.assertEqual(r["resumo"]["gasto_permitido"], 0.0)
        self.assertEqual(r["resumo"]["sinal_supervisao"], "vermelho")
        self.assertIn("freio", r["vereditos"][0]["motivos"][0])

    def test_proibida_bloqueia_mesmo_no_nivel_maximo(self):
        r = avaliar(politica(nivel_autonomia=4, acoes_proibidas=["exclusao"]),
                    [acao("exclusao", reversivel=False)])
        self.assertEqual(r["vereditos"][0]["veredito"], "bloquear")

    def test_escopo_fora_dos_trilhos_bloqueia_e_subpasta_passa(self):
        r = avaliar(politica(), [acao(escopo="financas"),
                                 acao(escopo="notas/2026-12"),
                                 acao(escopo="notas-secretas")])
        self.assertEqual([v["veredito"] for v in r["vereditos"]],
                         ["bloquear", "permitir", "bloquear"])

    def test_teto_por_acao_bloqueia(self):
        r = avaliar(politica(nivel_autonomia=3),
                    [acao("gasto", custo_estimado=50.01, escopo="relatorios")])
        self.assertEqual(r["vereditos"][0]["veredito"], "bloquear")

    def test_teto_do_dia_acumula_so_permitidas(self):
        pol = politica(nivel_autonomia=3)
        pol["limites"]["gasto_max_dia"] = 30.0
        pol["aprovacao_humana"]["acima_de_gasto"] = 0.0
        r = avaliar(pol, [acao("gasto", id="g1", custo_estimado=20.0),
                          acao("gasto", id="g2", custo_estimado=20.0)])
        self.assertEqual([v["veredito"] for v in r["vereditos"]],
                         ["permitir", "bloquear"])
        self.assertEqual(r["resumo"]["gasto_permitido"], 20.0)

    def test_max_acoes_dia_bloqueia(self):
        pol = politica()
        pol["limites"]["max_acoes_dia"] = 2
        r = avaliar(pol, [acao(id=f"a{i}") for i in range(3)])
        self.assertEqual([v["veredito"] for v in r["vereditos"]],
                         ["permitir", "permitir", "bloquear"])

    def test_nivel_abaixo_do_minimo_pede_aprovacao(self):
        r = avaliar(politica(nivel_autonomia=1), [acao("escrita_local")])
        self.assertEqual(r["vereditos"][0]["veredito"], "pedir_aprovacao")

    def test_nivel_zero_manual_pede_aprovacao_para_escrita(self):
        r = avaliar(politica(nivel_autonomia=0), [acao("leitura"), acao("resumo")])
        self.assertEqual([v["veredito"] for v in r["vereditos"]],
                         ["permitir", "pedir_aprovacao"])

    def test_tipo_desconhecido_fail_safe(self):
        r = avaliar(politica(nivel_autonomia=4), [acao("magia")])
        self.assertEqual(r["vereditos"][0]["veredito"], "pedir_aprovacao")

    def test_limiar_de_aprovacao_e_tempo_e_irreversivel(self):
        r = avaliar(politica(), [
            acao("resumo", id="c", custo_estimado=21.0),
            acao("resumo", id="t", duracao_min=31),
            acao("escrita_local", id="i", reversivel=False),
        ])
        self.assertEqual([v["veredito"] for v in r["vereditos"]],
                         ["pedir_aprovacao"] * 3)

    def test_aprovacao_pendente_nao_consome_orcamento(self):
        r = avaliar(politica(), [acao("gasto", custo_estimado=35.0),
                                 acao("resumo", custo_estimado=2.0)])
        self.assertEqual(r["resumo"]["gasto_permitido"], 2.0)

    def test_sinal_verde_quando_tudo_passa(self):
        r = avaliar(politica(), [acao()])
        self.assertEqual(r["resumo"]["sinal_supervisao"], "verde")

    def test_validacao(self):
        with self.assertRaises(ValueError):
            avaliar(politica(nivel_autonomia=9), [])
        with self.assertRaises(ValueError):
            avaliar(politica(), [acao(custo_estimado=-1)])
        with self.assertRaises(ValueError):
            avaliar(politica(), [{"descricao": "sem tipo"}])
        with self.assertRaises(ValueError):
            avaliar("nao-e-objeto", [])
        with self.assertRaises(ValueError):
            avaliar(politica(data_referencia="ontem"), [])


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)  # porta efêmera só para o teste
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _get(self, rota):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{rota}",
                                    timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_health(self):
        status, corpo = self._get("/api/health")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertTrue(dados["ok"])
        self.assertEqual(dados["agente"], "ara930")
        self.assertEqual(dados["porta"], 9300)

    def test_pagina_cabine_rotulada(self):
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("AUTONOMIA CONTROLADA", corpo)
        self.assertIn("PUXAR O FREIO", corpo)
        self.assertIn("Simulação rotulada", corpo)
        self.assertIn("FITA DE AUDITORIA", corpo)

    def test_demo_api(self):
        status, corpo = self._get("/api/demo")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertEqual(dados["resumo"]["acoes_permitir"], 5)

    def test_avaliar_post_com_freio(self):
        corpo_req = json.dumps(
            {"politica": politica(freio_ativado=True),
             "acoes": copy.deepcopy(ACOES_DEMO)}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/avaliar", data=corpo_req,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(dados["resumo"]["acoes_bloquear"], 12)

    def test_avaliar_post_invalido_400(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/avaliar",
            data=b'{"politica": {"nivel_autonomia": 9}, "acoes": []}',
            headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
