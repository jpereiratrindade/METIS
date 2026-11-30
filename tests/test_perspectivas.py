#!/usr/bin/env python3
"""Testes automatizados para Perspectivas Analíticas (METIS-DIR-PERSP-001)."""

import json
import os
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from urllib.error import HTTPError

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from api_server import MetisHandler  # noqa: E402
from metis_ops import DomainError, catalog, execute_operation  # noqa: E402
from perspectivas_service import (  # noqa: E402
    confrontar_perspectivas,
    investigar_cruzado,
    listar_perspectivas,
    obter_perspectiva,
)

DB_URL = os.environ.get("DATABASE_URL", "postgresql://metis:metis@127.0.0.1:5432/metis")


class TestPerspectivasAnaliticas(unittest.TestCase):
    def test_01_catalogo_eixos_e_perspectivas(self):
        res = listar_perspectivas(DB_URL)
        self.assertEqual(res["diretriz"], "METIS-DIR-PERSP-001")
        self.assertEqual(len(res["eixos_tematicos"]), 6)
        ids = {p["id"] for p in res["perspectivas"]}
        self.assertIn("PERSP-RES-SOCIOECO", ids)
        self.assertIn("PERSP-AGROECOLOGIA", ids)
        self.assertIn("PERSP-MOD-ECOLOGICA", ids)
        for p in res["perspectivas"]:
            self.assertFalse(p["adesao_institucional"])

    def test_02_separacao_epistemica_sem_calculo_obrigatorio_de_r(self):
        res = investigar_cruzado(
            DB_URL,
            perspectiva_id="PERSP-RES-SOCIOECO",
            questao_id="Q-PAMPA-INTENSIF",
            codigo_ibge="4301602",
            ano=2017,
            modelo=None,
            incluir_dpa=True,
        )
        sep = res["separacao_epistemica"]
        self.assertIn("observacao", sep)
        self.assertIn("interpretacao", sep)
        self.assertIn("projecao", sep)
        self.assertEqual(sep["observacao"]["municipio"]["codigo_ibge"], "4301602")
        self.assertIsNone(sep["observacao"]["modelo_eps"])
        self.assertIsNotNone(sep["observacao"]["censo_agropecuario"])
        self.assertIn("variaveis_ausentes", sep["interpretacao"]["avaliacao_presenca_metis"])

        res_com_modelo = investigar_cruzado(
            DB_URL,
            perspectiva_id="PERSP-RES-SOCIOECO",
            questao_id="Q-PAMPA-INTENSIF",
            codigo_ibge="4301602",
            ano=2017,
            modelo="EPS-EXP-004",
            incluir_dpa=True,
        )
        m_eps = res_com_modelo["separacao_epistemica"]["observacao"]["modelo_eps"]
        self.assertIsNotNone(m_eps)
        self.assertEqual(m_eps["modelo_id"], "EPS-EXP-004")

    def test_03_confronto_entre_perspectivas_contestavel(self):
        res = confrontar_perspectivas(DB_URL)
        self.assertGreaterEqual(len(res["relacoes"]), 3)
        for r in res["relacoes"]:
            self.assertTrue(r["revisavel"])
            self.assertTrue(r["contestavel"])

    def test_04_paridade_mcp_e_rest(self):
        nomes = {t["name"] for t in catalog(allow_writes=False)}
        self.assertIn("perspectives_catalog", nomes)
        self.assertIn("perspective_presence", nomes)

        mcp_cat = execute_operation(DB_URL, "perspectives_catalog", {}, {"client": "test"})
        mcp_pres = execute_operation(
            DB_URL,
            "perspective_presence",
            {"perspectiva_id": "PERSP-MOD-ECOLOGICA", "codigo_ibge": "4301602", "ano_referencia": 2017},
            {"client": "test"},
        )

        srv = ThreadingHTTPServer(("127.0.0.1", 0), MetisHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            port = srv.server_address[1]
            with urlopen(f"http://127.0.0.1:{port}/api/v1/perspectivas") as r:
                rest_cat = json.loads(r.read().decode("utf-8"))
            with urlopen(
                f"http://127.0.0.1:{port}/api/v1/perspectivas/PERSP-MOD-ECOLOGICA/presenca?codigo_ibge=4301602&ano=2017"
            ) as r:
                rest_pres = json.loads(r.read().decode("utf-8"))
            with self.assertRaises(HTTPError) as ctx:
                urlopen(f"http://127.0.0.1:{port}/api/v1/perspectivas/PERSP-RES-SOCIOECO/presenca?codigo_ibge=123")
            self.assertEqual(ctx.exception.code, 400)
        finally:
            srv.shutdown()
            srv.server_close()

        self.assertEqual(len(mcp_cat["perspectivas"]), len(rest_cat["perspectivas"]))
        self.assertEqual(
            mcp_pres["separacao_epistemica"]["observacao"]["censo_agropecuario"],
            rest_pres["separacao_epistemica"]["observacao"]["censo_agropecuario"],
        )

        with self.assertRaises(DomainError):
            execute_operation(DB_URL, "perspective_presence", {"perspectiva_id": "INEXISTENTE"}, {"client": "test"})


if __name__ == "__main__":
    unittest.main()
