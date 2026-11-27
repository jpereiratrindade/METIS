#!/usr/bin/env python3
"""
MÉTIS — ETL e Catálogo de Descritores de Produtividade (DPA) + Regionalizações Versionadas
Consome API SIDRA (IBGE Censo Agropecuário 2006 e 2017) e API Localidades IBGE,
preservando valores brutos, unidades, proveniência e estados explícitos de validade
(sem transformar ausência ou sigilo em zero).
"""

import hashlib
import json
import os
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import psycopg
from psycopg.rows import dict_row

DB_URL = os.environ.get("DATABASE_URL", "postgresql://metis:metis@127.0.0.1:5432/metis")
RAW_DIR = os.path.join("data", "raw", "dpa")
GERADOS_DIR = os.path.join("data", "gerados")
LOCALIDADES_PATH = os.path.join("data", "raw", "ibge_localidades_rs.json")

# Fator IPCA Dez/2006 (2615.05) -> Dez/2017 (4916.46) via SIDRA tabela 1737 var 2266
IPCA_2006_TO_2017 = 4916.46 / 2615.05

CATALOGO_DESCRITORES = [
    {
        "id": "trab_vp_pessoa",
        "familia": "trabalho",
        "nome": "Produtividade do trabalho (V*/L)",
        "formula": "valor_producao_reais / pessoal_ocupado_pessoas",
        "unidade": "R$/pessoa",
        "atividade": "agropecuaria_total",
        "eh_proxy": True,
        "dupla_representacao_p": False,
        "monetario": True,
        "numerador_codigo": "valor_producao_reais",
        "denominador_codigo": "pessoal_ocupado_pessoas",
        "comparabilidade_2006_2017": "comparavel_com_deflator",
        "k_padrao": 50000.0,
        "descricao": "Proxy de produtividade do trabalho usando contagem de pessoas ocupadas em 31/12 (não horas trabalhadas).",
    },
    {
        "id": "tec_vp_trator_proxy",
        "familia": "tecnologica",
        "nome": "Produtividade tecnológica proxy por trator (V*/M)",
        "formula": "valor_producao_reais / tratores_unidades",
        "unidade": "R$/trator",
        "atividade": "agropecuaria_total",
        "eh_proxy": True,
        "dupla_representacao_p": False,
        "monetario": True,
        "numerador_codigo": "valor_producao_reais",
        "denominador_codigo": "tratores_unidades",
        "comparabilidade_2006_2017": "comparavel_com_deflator_proxy",
        "k_padrao": 500000.0,
        "descricao": "Proxy separada por número de tratores (K_s indisponível no Censo). Não confundir com tratores/ha.",
    },
    {
        "id": "econ_vp_despesa",
        "familia": "economica",
        "nome": "Razão econômica produção/despesa (V/G)",
        "formula": "valor_producao_reais / despesas_realizadas_reais",
        "unidade": "razão adimensional",
        "atividade": "agropecuaria_total",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "valor_producao_reais",
        "denominador_codigo": "despesas_realizadas_reais",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 1.5,
        "descricao": "Razão entre valor bruto da produção e despesas realizadas no ano (não representa lucro líquido).",
    },
    {
        "id": "econ_vp_area",
        "familia": "economica",
        "nome": "Produtividade monetária da terra (V*/A)",
        "formula": "valor_producao_reais / area_estabelecimentos_ha",
        "unidade": "R$/ha",
        "atividade": "agropecuaria_total",
        "eh_proxy": False,
        "dupla_representacao_p": True,
        "monetario": True,
        "numerador_codigo": "valor_producao_reais",
        "denominador_codigo": "area_estabelecimentos_ha",
        "comparabilidade_2006_2017": "comparavel_com_deflator",
        "k_padrao": 1500.0,
        "descricao": "Já integra P original (densidade monetária). Não incluir novamente sem explicitar dupla representação.",
    },
    {
        "id": "fis_soja_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Soja em grão",
        "formula": "qtd_soja_t / area_colhida_soja_ha",
        "unidade": "t/ha",
        "atividade": "soja_em_grao",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 3.0,
        "descricao": "Rendimento físico da lavoura temporária de soja em grão (toneladas por hectare colhido).",
    },
    {
        "id": "fis_milho_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Milho em grão",
        "formula": "qtd_milho_t / area_colhida_milho_ha",
        "unidade": "t/ha",
        "atividade": "milho_em_grao",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 5.0,
        "descricao": "Rendimento físico da lavoura temporária de milho em grão (toneladas por hectare colhido).",
    },
    {
        "id": "fis_arroz_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Arroz em casca",
        "formula": "qtd_arroz_t / area_colhida_arroz_ha",
        "unidade": "t/ha",
        "atividade": "arroz_em_casca",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 7.0,
        "descricao": "Rendimento físico da lavoura temporária de arroz em casca (toneladas por hectare colhido).",
    },
    {
        "id": "fis_trigo_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Trigo em grão",
        "formula": "qtd_trigo_t / area_colhida_trigo_ha",
        "unidade": "t/ha",
        "atividade": "trigo_em_grao",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 2.5,
        "descricao": "Rendimento físico da lavoura temporária de trigo em grão (toneladas por hectare colhido).",
    },
    {
        "id": "fis_feijao_preto_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Feijão preto em grão",
        "formula": "qtd_feijao_preto_t / area_colhida_feijao_preto_ha",
        "unidade": "t/ha",
        "atividade": "feijao_preto_em_grao",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 1.5,
        "descricao": "Rendimento físico da lavoura temporária de feijão preto em grão (t/ha).",
    },
    {
        "id": "fis_fumo_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Fumo em folha seca",
        "formula": "qtd_fumo_t / area_colhida_fumo_ha",
        "unidade": "t/ha",
        "atividade": "fumo_folha_seca",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 2.0,
        "descricao": "Rendimento físico da lavoura temporária de fumo em folha seca (t/ha).",
    },
    {
        "id": "fis_mandioca_t_ha",
        "familia": "fisica",
        "nome": "Produtividade física — Mandioca",
        "formula": "qtd_mandioca_t / area_colhida_mandioca_ha",
        "unidade": "t/ha",
        "atividade": "mandioca",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_produzida_t",
        "denominador_codigo": "area_colhida_ha",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 15.0,
        "descricao": "Rendimento físico da lavoura temporária de mandioca (t/ha).",
    },
    {
        "id": "fis_leite_l_vaca",
        "familia": "fisica",
        "nome": "Produtividade física — Leite de vaca",
        "formula": "qtd_leite_litros / vacas_ordenhadas_cabecas",
        "unidade": "litros/vaca",
        "atividade": "leite_de_vaca",
        "eh_proxy": False,
        "dupla_representacao_p": False,
        "monetario": False,
        "numerador_codigo": "qtd_leite_litros",
        "denominador_codigo": "vacas_ordenhadas_cabecas",
        "comparabilidade_2006_2017": "comparavel",
        "k_padrao": 3000.0,
        "descricao": "Produção anual de leite de vaca por vaca ordenhada (litros/cabeça).",
    },
]

CULTURAS_226 = {
    "4896": "soja_em_grao",
    "4888": "milho_em_grao",
    "4851": "arroz_em_casca",
    "4901": "trigo_em_grao",
    "111675": "feijao_preto_em_grao",
    "111678": "fumo_folha_seca",
    "4885": "mandioca",
}


def fetch_cached_sidra(cache_name: str, url: str) -> Tuple[Any, str]:
    os.makedirs(RAW_DIR, exist_ok=True)
    path = os.path.join(RAW_DIR, cache_name)
    if not os.path.exists(path):
        print(f"  [SIDRA] Baixando {cache_name}...")
        raw = subprocess.check_output(["curl", "-g", "-sSL", url], timeout=90)
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, list):
            raise RuntimeError(f"Resposta SIDRA inválida para {cache_name}: {str(parsed)[:200]}")
        with open(path, "wb") as f:
            f.write(raw)
    else:
        with open(path, "rb") as f:
            raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    return json.loads(raw.decode("utf-8")), sha


def parse_sidra_estado(raw_val: Any, scale: float = 1.0) -> Tuple[Optional[float], str]:
    """Converte valor SIDRA preservando explicitamente zero observado, sigilo (X) e ausência."""
    if raw_val is None:
        return None, "ausente"
    s = str(raw_val).strip()
    if s == "X":
        return None, "suprimido"
    if s in ("", "NA", "..", "..."):
        return None, "ausente"
    if s == "-":
        return 0.0, "valido"
    try:
        v = float(s)
        if v < 0:
            return None, "inconsistente"
        return v * scale, "valido"
    except ValueError:
        return None, "ausente"


def importar_regionalizacoes(cur) -> None:
    if not os.path.exists(LOCALIDADES_PATH):
        raw = subprocess.check_output(
            ["curl", "-g", "-sSL", "https://servicodados.ibge.gov.br/api/v1/localidades/estados/43/municipios"],
            timeout=60,
        )
        with open(LOCALIDADES_PATH, "wb") as f:
            f.write(raw)
    with open(LOCALIDADES_PATH, "r", encoding="utf-8") as f:
        muns = json.load(f)

    definicoes = [
        ("IBGE_RG_IMEDIATA_2017", "Regiões Geográficas Imediatas (IBGE 2017)", "oficial_ibge", "fixa_retrospectiva", "2017", "IBGE Localidades API v1"),
        ("IBGE_RG_INTERMEDIARIA_2017", "Regiões Geográficas Intermediárias (IBGE 2017)", "oficial_ibge", "fixa_retrospectiva", "2017", "IBGE Localidades API v1"),
        ("IBGE_MICRORREGIAO_1990", "Microrregiões Geográficas (IBGE 1990)", "oficial_ibge", "historica", "1990", "IBGE Localidades API v1"),
        ("IBGE_MESORREGIAO_1990", "Mesorregiões Geográficas (IBGE 1990)", "oficial_ibge", "historica", "1990", "IBGE Localidades API v1"),
    ]
    for rid, nome, tipo, nat, ver, fonte in definicoes:
        cur.execute(
            """INSERT INTO regionalizacoes (id, nome, tipo, natureza_temporal, versao, fonte)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (id) DO UPDATE SET nome = EXCLUDED.nome, natureza_temporal = EXCLUDED.natureza_temporal""",
            (rid, nome, tipo, nat, ver, fonte),
        )

    for m in muns:
        ibge = str(m["id"])
        ri = m["regiao-imediata"]
        rg = ri["regiao-intermediaria"]
        mic = m["microrregiao"]
        mes = mic["mesorregiao"]
        pares = [
            ("IBGE_RG_IMEDIATA_2017", str(ri["id"]), ri["nome"]),
            ("IBGE_RG_INTERMEDIARIA_2017", str(rg["id"]), rg["nome"]),
            ("IBGE_MICRORREGIAO_1990", str(mic["id"]), mic["nome"]),
            ("IBGE_MESORREGIAO_1990", str(mes["id"]), mes["nome"]),
        ]
        for rz_id, reg_id, reg_nome in pares:
            cur.execute(
                """INSERT INTO regioes (regionalizacao_id, id, codigo_oficial, nome, uf)
                   VALUES (%s, %s, %s, %s, 'RS')
                   ON CONFLICT (regionalizacao_id, id) DO UPDATE SET nome = EXCLUDED.nome""",
                (rz_id, reg_id, reg_id, reg_nome),
            )
            cur.execute(
                """INSERT INTO regiao_municipios (regionalizacao_id, regiao_id, codigo_ibge)
                   VALUES (%s, %s, %s)
                   ON CONFLICT (regionalizacao_id, codigo_ibge) DO UPDATE SET regiao_id = EXCLUDED.regiao_id""",
                (rz_id, reg_id, ibge),
            )
    print(f"  -> Regionalizações IBGE importadas para {len(muns)} municípios.")


def extrair_serie_simples(data: Any, ano: str, scale: float = 1.0) -> Dict[str, Tuple[Optional[float], str]]:
    out: Dict[str, Tuple[Optional[float], str]] = {}
    for res in data[0]["resultados"]:
        for item in res["series"]:
            ibge = str(item["localidade"]["id"])
            val, st = parse_sidra_estado(item["serie"].get(ano), scale=scale)
            out[ibge] = (val, st)
    return out


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(GERADOS_DIR, exist_ok=True)

    # Fontes SIDRA verificadas (2017 e 2006)
    urls = {
        "sidra_2017_trabalho_6887.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/6887/periodos/2017/variaveis/185"
            "?localidades=N6[N3[43]]&classificacao=829[46302]|12578[112967]|12440[110016]",
            2017, "6887", "185", "829[46302]|12578[112967]|12440[110016]", "pessoal_ocupado_pessoas", "pessoas", 1.0,
        ),
        "sidra_2006_trabalho_956.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/956/periodos/2006/variaveis/2379"
            "?localidades=N6[N3[43]]&classificacao=2[0]|218[0]|12517[113601]|220[0]",
            2006, "956", "2379", "2[0]|218[0]|12517[113601]|220[0]", "pessoal_ocupado_pessoas", "pessoas", 1.0,
        ),
        "sidra_2017_tratores_6869.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/6869/periodos/2017/variaveis/1862"
            "?localidades=N6[N3[43]]&classificacao=829[46302]|12605[113521]|12564[41145]|12771[45951]",
            2017, "6869", "1862", "829[46302]|12605[113521]|12564[41145]|12771[45951]", "tratores_unidades", "unidades", 1.0,
        ),
        "sidra_2006_tratores_3641.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/3641/periodos/2006/variaveis/1862"
            "?localidades=N6[N3[43]]&classificacao=12605[113521]|10[0]|16[0]|11[0]|12[0]|27[0]",
            2006, "3641", "1862", "12605[113521]|10[0]|16[0]|11[0]|12[0]|27[0]", "tratores_unidades", "unidades", 1.0,
        ),
        "sidra_2017_despesas_6899.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/6899/periodos/2017/variaveis/1996"
            "?localidades=N6[N3[43]]&classificacao=829[46302]|210[113946]|218[46502]|12517[113601]",
            2017, "6899", "1996", "829[46302]|210[113946]|218[46502]|12517[113601]", "despesas_realizadas_reais", "R$", 1000.0,
        ),
        "sidra_2006_despesas_833.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/833/periodos/2006/variaveis/1996"
            "?localidades=N6[N3[43]]&classificacao=210[113946]|218[0]|12517[113601]|220[0]",
            2006, "833", "1996", "210[113946]|218[0]|12517[113601]|220[0]", "despesas_realizadas_reais", "R$", 1000.0,
        ),
    }

    culturas_ids = ",".join(CULTURAS_226.keys())
    lavouras = {
        "sidra_2017_lavoura_6957.json": (
            f"https://servicodados.ibge.gov.br/api/v3/agregados/6957/periodos/2017/variaveis/10085|10089"
            f"?localidades=N6[N3[43]]&classificacao=829[46302]|226[{culturas_ids}]|218[46502]|12517[113601]",
            2017, "6957", "10085", "10089",
        ),
        "sidra_2006_lavoura_822.json": (
            f"https://servicodados.ibge.gov.br/api/v3/agregados/822/periodos/2006/variaveis/214|216"
            f"?localidades=N6[N3[43]]&classificacao=226[{culturas_ids}]|218[0]|12517[113601]|220[0]|12523[0]",
            2006, "822", "214", "216",
        ),
    }

    leite = {
        "sidra_2017_leite_6912.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/6912/periodos/2017/variaveis/2073|2074"
            "?localidades=N6[N3[43]]&classificacao=829[46302]|218[46502]|3244[47078]",
            2017, "6912",
        ),
        "sidra_2006_leite_1673.json": (
            "https://servicodados.ibge.gov.br/api/v3/agregados/1673/periodos/2006/variaveis/2073|2074"
            "?localidades=N6[N3[43]]&classificacao=341[0]|342[0]|343[0]|12517[113601]",
            2006, "1673",
        ),
    }

    print("=== MÉTIS: ETL DPA & Regionalizações ===")
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            importar_regionalizacoes(cur)

            # Deflatores
            cur.execute(
                """INSERT INTO deflatores_economicos (id, ano_origem, ano_base, indice, fator, fonte, metodologia)
                   VALUES
                     ('IPCA_IBGE_2006_2017', 2006, 2017, 'IPCA', %s, 'IBGE SIDRA tabela 1737 var 2266', 'Razão índice dez/2017 (4916.46) / dez/2006 (2615.05)'),
                     ('IPCA_IBGE_2017_2017', 2017, 2017, 'IPCA', 1.0, 'IBGE SIDRA tabela 1737 var 2266', 'Ano-base 2017')
                   ON CONFLICT (id) DO UPDATE SET fator = EXCLUDED.fator""",
                (IPCA_2006_TO_2017,),
            )

            # Catálogo de descritores
            for d in CATALOGO_DESCRITORES:
                cur.execute(
                    """INSERT INTO catalogo_descritores_dpa
                       (id, familia, nome, formula, unidade, atividade, eh_proxy, dupla_representacao_p, monetario, numerador_codigo, denominador_codigo, comparabilidade_2006_2017, k_padrao, descricao)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (id) DO UPDATE SET
                         nome=EXCLUDED.nome, formula=EXCLUDED.formula, unidade=EXCLUDED.unidade,
                         eh_proxy=EXCLUDED.eh_proxy, k_padrao=EXCLUDED.k_padrao, descricao=EXCLUDED.descricao""",
                    (
                        d["id"], d["familia"], d["nome"], d["formula"], d["unidade"],
                        d["atividade"], d["eh_proxy"], d["dupla_representacao_p"], d["monetario"],
                        d["numerador_codigo"], d["denominador_codigo"], d["comparabilidade_2006_2017"],
                        d["k_padrao"], d["descricao"],
                    ),
                )

            cur.execute("SELECT codigo_ibge FROM municipios ORDER BY codigo_ibge")
            todos_ibge = [r["codigo_ibge"] for r in cur.fetchall()]

            # Reaproveitar valor_producao_reais e area_estabelecimentos_ha já homologados
            cur.execute("SELECT codigo_ibge, ano_referencia, valor_producao_reais, area_estabelecimentos_ha, fonte_id FROM observacoes_censitarias")
            base_obs: Dict[Tuple[int, str], Dict[str, Any]] = {}
            for r in cur.fetchall():
                base_obs[(int(r["ano_referencia"]), r["codigo_ibge"])] = r
                for v_cod, val, un in [
                    ("valor_producao_reais", r["valor_producao_reais"], "R$"),
                    ("area_estabelecimentos_ha", r["area_estabelecimentos_ha"], "ha"),
                ]:
                    st = "valido" if val is not None else "ausente"
                    cur.execute(
                        """INSERT INTO observacoes_dpa_variaveis
                           (codigo_ibge, ano_referencia, variavel_codigo, atividade, valor, unidade, estado_dado, tabela_sidra, variavel_sidra, classificacao_sidra, fonte_id, sha256_origem)
                           VALUES (%s,%s,%s,'agropecuaria_total',%s,%s,%s,'homologada','homologada','homologada',%s,'reutilizado_observacoes_censitarias')
                           ON CONFLICT (codigo_ibge, ano_referencia, variavel_codigo, atividade) DO UPDATE
                           SET valor=EXCLUDED.valor, estado_dado=EXCLUDED.estado_dado""",
                        (r["codigo_ibge"], int(r["ano_referencia"]), v_cod, float(val) if val is not None else None, un, st, r["fonte_id"]),
                    )

            # Baixar e inserir séries simples (trabalho, tratores, despesas)
            for fname, (url, ano, tab, var_id, clf, v_cod, un, scale) in urls.items():
                data, sha = fetch_cached_sidra(fname, url)
                mapa = extrair_serie_simples(data, str(ano), scale=scale)
                for ibge in todos_ibge:
                    val, st = mapa.get(ibge, (None, "ausente"))
                    cur.execute(
                        """INSERT INTO observacoes_dpa_variaveis
                           (codigo_ibge, ano_referencia, variavel_codigo, atividade, valor, unidade, estado_dado, tabela_sidra, variavel_sidra, classificacao_sidra, fonte_id, sha256_origem)
                           VALUES (%s,%s,%s,'agropecuaria_total',%s,%s,%s,%s,%s,%s,%s,%s)
                           ON CONFLICT (codigo_ibge, ano_referencia, variavel_codigo, atividade) DO UPDATE
                           SET valor=EXCLUDED.valor, estado_dado=EXCLUDED.estado_dado, sha256_origem=EXCLUDED.sha256_origem""",
                        (ibge, ano, v_cod, val, un, st, tab, var_id, clf, f"SIDRA_{tab}_{ano}", sha),
                    )

            # Lavouras temporárias (226)
            for fname, (url, ano, tab, var_qtd, var_area) in lavouras.items():
                data, sha = fetch_cached_sidra(fname, url)
                for var_block in data:
                    vid = str(var_block["id"])
                    v_cod = "qtd_produzida_t" if vid == var_qtd else "area_colhida_ha"
                    un = "t" if vid == var_qtd else "ha"
                    for res in var_block["resultados"]:
                        prod_id = None
                        for c in res["classificacoes"]:
                            if str(c["id"]) == "226":
                                prod_id = str(list(c["categoria"].keys())[0])
                        ativ = CULTURAS_226.get(prod_id)
                        if not ativ:
                            continue
                        seen = set()
                        for item in res["series"]:
                            ibge = str(item["localidade"]["id"])
                            seen.add(ibge)
                            val, st = parse_sidra_estado(item["serie"].get(str(ano)), 1.0)
                            cur.execute(
                                """INSERT INTO observacoes_dpa_variaveis
                                   (codigo_ibge, ano_referencia, variavel_codigo, atividade, valor, unidade, estado_dado, tabela_sidra, variavel_sidra, classificacao_sidra, fonte_id, sha256_origem)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                                   ON CONFLICT (codigo_ibge, ano_referencia, variavel_codigo, atividade) DO UPDATE
                                   SET valor=EXCLUDED.valor, estado_dado=EXCLUDED.estado_dado, sha256_origem=EXCLUDED.sha256_origem""",
                                (ibge, ano, v_cod, ativ, val, un, st, tab, vid, f"226[{prod_id}]", f"SIDRA_{tab}_{ano}", sha),
                            )

            # Leite de vaca
            for fname, (url, ano, tab) in leite.items():
                data, sha = fetch_cached_sidra(fname, url)
                for var_block in data:
                    vid = str(var_block["id"])
                    v_cod = "vacas_ordenhadas_cabecas" if vid == "2073" else "qtd_leite_litros"
                    un = "cabeças" if vid == "2073" else "litros"
                    scale = 1.0 if vid == "2073" else 1000.0
                    for res in var_block["resultados"]:
                        for item in res["series"]:
                            ibge = str(item["localidade"]["id"])
                            val, st = parse_sidra_estado(item["serie"].get(str(ano)), scale)
                            cur.execute(
                                """INSERT INTO observacoes_dpa_variaveis
                                   (codigo_ibge, ano_referencia, variavel_codigo, atividade, valor, unidade, estado_dado, tabela_sidra, variavel_sidra, classificacao_sidra, fonte_id, sha256_origem)
                                   VALUES (%s,%s,%s,'leite_de_vaca',%s,%s,%s,%s,%s,'leite',%s,%s)
                                   ON CONFLICT (codigo_ibge, ano_referencia, variavel_codigo, atividade) DO UPDATE
                                   SET valor=EXCLUDED.valor, estado_dado=EXCLUDED.estado_dado, sha256_origem=EXCLUDED.sha256_origem""",
                                (ibge, ano, v_cod, val, un, st, tab, vid, f"SIDRA_{tab}_{ano}", sha),
                            )

            # Materializar descritores_dpa_municipais (nominal e brl_2017_ipca)
            cur.execute("SELECT * FROM observacoes_dpa_variaveis")
            obs_map: Dict[Tuple[str, int, str, str], Dict[str, Any]] = {}
            for r in cur.fetchall():
                obs_map[(r["codigo_ibge"], int(r["ano_referencia"]), r["variavel_codigo"], r["atividade"])] = r

            cobertura: Dict[str, Any] = {}
            for ano in (2006, 2017):
                fator = IPCA_2006_TO_2017 if ano == 2006 else 1.0
                for d in CATALOGO_DESCRITORES:
                    bases = [("nominal", 1.0), ("brl_2017_ipca", fator)] if d["monetario"] else [("nominal", 1.0)]
                    for base_mon, defl in bases:
                        counts: Dict[str, int] = {}
                        for ibge in todos_ibge:
                            num_o = obs_map.get((ibge, ano, d["numerador_codigo"], d["atividade"]))
                            den_o = obs_map.get((ibge, ano, d["denominador_codigo"], d["atividade"]))
                            num_v = num_o["valor"] if num_o else None
                            den_v = den_o["valor"] if den_o else None
                            num_st = num_o["estado_dado"] if num_o else "ausente"
                            den_st = den_o["estado_dado"] if den_o else "ausente"

                            if num_st == "suprimido" or den_st == "suprimido":
                                estado = "suprimido"
                                val_nom, val_real = None, None
                            elif num_st != "valido" or den_st != "valido" or num_v is None or den_v is None:
                                estado = "ausente"
                                val_nom, val_real = None, None
                            elif den_v == 0.0:
                                estado = "denominador_zero"
                                val_nom, val_real = None, None
                            else:
                                estado = "calculavel"
                                val_nom = num_v / den_v
                                val_real = val_nom * defl

                            counts[estado] = counts.get(estado, 0) + 1
                            h = hashlib.sha256(f"{ibge}|{ano}|{d['id']}|{base_mon}|{num_v}|{den_v}|{estado}".encode()).hexdigest()
                            cur.execute(
                                """INSERT INTO descritores_dpa_municipais
                                   (codigo_ibge, ano_referencia, descritor_id, numerador_bruto, denominador_bruto, valor_nominal, valor_real, base_monetaria, deflator_fator, estado_validade, eh_proxy, versao, hash_calculo)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'0.1.0',%s)
                                   ON CONFLICT (codigo_ibge, ano_referencia, descritor_id, base_monetaria) DO UPDATE
                                   SET numerador_bruto=EXCLUDED.numerador_bruto, denominador_bruto=EXCLUDED.denominador_bruto,
                                       valor_nominal=EXCLUDED.valor_nominal, valor_real=EXCLUDED.valor_real,
                                       deflator_fator=EXCLUDED.deflator_fator, estado_validade=EXCLUDED.estado_validade,
                                       hash_calculo=EXCLUDED.hash_calculo""",
                                (ibge, ano, d["id"], num_v, den_v, val_nom, val_real, base_mon, defl, estado, d["eh_proxy"], h),
                            )
                        if base_mon == "nominal":
                            cobertura[f"{ano}:{d['id']}"] = counts
        conn.commit()

    cov_path = os.path.join(GERADOS_DIR, "dpa_cobertura_2006_2017.json")
    with open(cov_path, "w", encoding="utf-8") as f:
        json.dump(cobertura, f, ensure_ascii=False, indent=2)
    print(f"=== ETL DPA concluído! Cobertura salva em {cov_path} ===")
    for k, v in cobertura.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
