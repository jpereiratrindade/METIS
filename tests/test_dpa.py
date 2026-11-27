#!/usr/bin/env python3
"""
MÉTIS — Testes Automatizados DPA, Regionalizações, Equivalência C++26/Python, REST e MCP
Critérios de aceitação da Seção 7 de METIS-DIR-DPA-001 v0.1.0.
"""

import csv
import json
import math
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from api_server import MetisHandler  # noqa: E402
from dpa_service import (  # noqa: E402
    DEFAULT_DPA_CONFIG,
    consultar_descritores_municipios,
    consultar_regional_dpa,
    invoke_cpp_dpa_eval,
    listar_catalogo_dpa,
)
from metis_ops import execute_operation  # noqa: E402

DB_URL = os.environ.get("DATABASE_URL", "postgresql://metis:metis@127.0.0.1:5432/metis")


class TestDPA(unittest.TestCase):
    def test_01_equivalencia_cpp_com_fixture_bage_28_resultados(self):
        """Reproduz os 28 resultados de METIS-EXP-DPA-001_v0.1.0.csv via núcleo C++26."""
        fixture_csv = os.path.join(REPO_ROOT, "fixtures", "METIS-EXP-DPA-001_v0.1.0.csv")
        with open(fixture_csv, "r", encoding="utf-8") as f:
            expected_rows = list(csv.DictReader(f))
        self.assertEqual(len(expected_rows), 28)

        bage_row = {
            "codigo_ibge": "4301602",
            "municipio": "Bagé",
            "ano_referencia": "2017",
            "area_estabelecimentos_ha": 365428,
            "pastagem_natural_ha": 185738,
            "mata_natural_ha": 28375,
            "valor_producao_reais": 444983000,
            "estabelecimentos_total": 1127,
            "estabelecimentos_orientacao_tecnica": 374,
            "estabelecimentos_associados": 504,
            "d_trab": 1.50,
            "d_tec": 1.28,
            "d_fis": 1.10,
            "d_econ_desp": 0.75,
            "d_econ_terra": None,
        }

        for exp in expected_rows:
            cfg = {
                **DEFAULT_DPA_CONFIG,
                "a_trab": float(exp["peso_trab"]),
                "a_tec": float(exp["peso_tec"]),
                "a_fis": float(exp["peso_fis"]),
                "a_econ_desp": float(exp["peso_econ_desp"]),
                "k_trab": 1.0,
                "k_tec": 1.0,
                "k_fis": 1.0,
                "k_econ_desp": 1.0,
            }
            res = invoke_cpp_dpa_eval([bage_row], modelo=exp["modelo"], cfg=cfg)[0]
            self.assertAlmostEqual(res["produtiva"], float(exp["P_base"]), places=9)
            self.assertAlmostEqual(res["p_experimental"], float(exp["P_experimental"]), places=9)
            self.assertAlmostEqual(res["resiliencia"], float(exp["R_base"]), places=9)
            self.assertAlmostEqual(res["r_experimental"], float(exp["R_experimental"]), places=9)
            self.assertAlmostEqual(res["delta_r"], float(exp["delta_R"]), places=9)

    def test_02_identidade_pesos_nulos_497_municipios(self):
        """Com pesos nulos, C++26 recupera exatamente R original em 2017 e 2006."""
        for ano in (2017, 2006):
            res = consultar_descritores_municipios(DB_URL, ano=ano, modelo="EPS-EXP-004")
            self.assertEqual(res["total_municipios"], 497)
            validos = [m for m in res["municipios"] if m["avaliacao"]["status"] == "experimental"]
            self.assertGreater(len(validos), 485)
            for m in validos:
                ev = m["avaliacao"]
                self.assertEqual(ev["status_dpa"], "inativo")
                self.assertAlmostEqual(ev["r_experimental"], ev["resiliencia"], places=12)
                self.assertAlmostEqual(ev["delta_r"], 0.0, places=12)

    def test_03_experimento_real_rs_497_e_nao_fabricacao_cobertura(self):
        """Executa operador DPA sobre dados reais SIDRA (497 municípios) sem fabricar cobertura."""
        cfg = {
            **DEFAULT_DPA_CONFIG,
            "fis_id": "fis_soja_t_ha",
            "a_trab": 0.1,
            "a_tec": 0.1,
            "a_fis": 0.1,
        }
        res = consultar_descritores_municipios(DB_URL, ano=2017, modelo="EPS-EXP-004", cfg=cfg)
        ativos = [m for m in res["municipios"] if m["avaliacao"]["status_dpa"] == "experimental_dpa"]
        indisp = [m for m in res["municipios"] if m["avaliacao"]["status_dpa"] == "dpa_indisponivel"]
        self.assertGreater(len(ativos), 380)
        self.assertGreater(len(indisp), 30)  # municípios sem soja ou com sigilo não são fabricados
        for m in indisp:
            self.assertIsNone(m["avaliacao"]["r_experimental"])

    def test_04_agregacao_regional_modo_a_e_modo_b(self):
        """Verifica distinção entre Modo A (distribuição) e Modo B (totais primários) e bloqueio REF-001."""
        cfg = {**DEFAULT_DPA_CONFIG, "a_trab": 0.1, "a_tec": 0.1}
        reg = consultar_regional_dpa(DB_URL, regionalizacao_id="IBGE_RG_IMEDIATA_2017", ano=2017, modelo="EPS-EXP-004", cfg=cfg)
        self.assertEqual(reg["total_regioes"], 43)
        bage_reg = [r for r in reg["regioes"] if r["regiao_nome"] == "Bagé"][0]
        ma = bage_reg["modo_a_distribuicao_municipal"]
        mb = bage_reg["modo_b_unidade_regional"]
        self.assertIsNotNone(mb["descritores"]["trabalho"]["valor"])
        self.assertIsNotNone(mb["eps"]["resiliencia_regiao"])
        # Média de R municipal != R da unidade regional (em geral)
        self.assertNotAlmostEqual(ma["resiliencia"]["media"], mb["eps"]["resiliencia_regiao"], places=4)

        # EPS-REF-001 não deve aplicar percentis municipais automaticamente à região
        reg_ref = consultar_regional_dpa(DB_URL, regionalizacao_id="IBGE_RG_INTERMEDIARIA_2017", ano=2017, modelo="EPS-REF-001")
        self.assertEqual(reg_ref["total_regioes"], 8)
        self.assertEqual(reg_ref["regioes"][0]["modo_b_unidade_regional"]["eps"]["status"], "nao_definido_para_escala_regional")

    def test_05_paridade_mcp_e_rest(self):
        """Verifica paridade entre MCP (dpa_catalog, dpa_evaluate, dpa_regional) e API REST."""
        cat = execute_operation(DB_URL, "dpa_catalog", {}, {})
        self.assertGreaterEqual(len(cat["descritores"]), 12)
        self.assertGreaterEqual(len(cat["regionalizacoes"]), 4)

        ev_mcp = execute_operation(DB_URL, "dpa_evaluate", {"codigo_ibge": "4301602", "ano_referencia": 2017, "modelo_id": "EPS-EXP-004", "parametros": {"a_trab": 0.1}}, {})
        self.assertEqual(ev_mcp["total_municipios"], 1)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), MetisHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/dpa/municipios?codigo_ibge=4301602&ano=2017&modelo=EPS-EXP-004&a_trab=0.1") as resp:
                ev_rest = json.loads(resp.read().decode("utf-8"))
            self.assertAlmostEqual(
                ev_mcp["municipios"][0]["avaliacao"]["r_experimental"],
                ev_rest["municipios"][0]["avaliacao"]["r_experimental"],
                places=12,
            )
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/dpa/municipios/4301602/dossie?a_trab=0.1") as resp:
                dossie = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(dossie["2017"]["avaliacao"]), 4)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
