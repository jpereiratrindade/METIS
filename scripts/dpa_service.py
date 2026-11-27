#!/usr/bin/env python3
"""
MÉTIS — Serviço Compartilhado DPA & Regionalizações (fonte computacional única via núcleo C++26)
Usado pela API REST (api_server.py) e pelo servidor MCP (metis_ops.py).
"""

import csv
import hashlib
import io
import json
import math
import os
import statistics
import subprocess
import uuid
from typing import Any, Dict, List, Optional, Tuple

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CPP_BIN = os.path.join(REPO_ROOT, "build", "resiliencia-rs")

MODELOS_VALIDOS = ("EPS-REF-001", "EPS-EXP-002", "EPS-EXP-003", "EPS-EXP-004")

DEFAULT_DPA_CONFIG = {
    "trab_id": "trab_vp_pessoa",
    "tec_id": "tec_vp_trator_proxy",
    "fis_id": "fis_soja_t_ha",
    "econ_desp_id": "econ_vp_despesa",
    "econ_terra_id": "econ_vp_area",
    "base_monetaria": "brl_2017_ipca",
    "a_trab": 0.0,
    "a_tec": 0.0,
    "a_fis": 0.0,
    "a_econ_desp": 0.0,
    "a_econ_terra": 0.0,
    "k_trab": 50000.0,
    "k_tec": 500000.0,
    "k_fis": 3.0,
    "k_econ_desp": 1.5,
    "k_econ_terra": 1500.0,
    "k_produtiva": 1500.0,
    "we": 0.33,
    "wp": 0.33,
    "ws": 0.34,
    "lambda_interativo": 0.5,
}


def invoke_cpp_dpa_eval(rows: List[Dict[str, Any]], modelo: str = "ALL", cfg: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Executa o núcleo C++26 (build/resiliencia-rs dpa-eval) como fonte computacional única."""
    if not os.path.exists(CPP_BIN):
        raise RuntimeError(f"Binário C++26 não encontrado em {CPP_BIN}")
    c = {**DEFAULT_DPA_CONFIG, **(cfg or {})}
    cmd = [
        CPP_BIN, "dpa-eval",
        "--model", modelo,
        "--k", str(c["k_produtiva"]),
        "--we", str(c["we"]),
        "--wp", str(c["wp"]),
        "--ws", str(c["ws"]),
        "--lambda", str(c["lambda_interativo"]),
        "--a-trab", str(c["a_trab"]),
        "--a-tec", str(c["a_tec"]),
        "--a-fis", str(c["a_fis"]),
        "--a-econ-desp", str(c["a_econ_desp"]),
        "--a-econ-terra", str(c["a_econ_terra"]),
        "--k-trab", str(c["k_trab"]),
        "--k-tec", str(c["k_tec"]),
        "--k-fis", str(c["k_fis"]),
        "--k-econ-desp", str(c["k_econ_desp"]),
        "--k-econ-terra", str(c["k_econ_terra"]),
    ]
    buf = io.StringIO()
    cols = [
        "codigo_ibge", "municipio", "ano_referencia", "area_estabelecimentos_ha",
        "pastagem_natural_ha", "mata_natural_ha", "valor_producao_reais",
        "estabelecimentos_total", "estabelecimentos_orientacao_tecnica", "estabelecimentos_associados",
        "d_trab", "d_tec", "d_fis", "d_econ_desp", "d_econ_terra",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})

    proc = subprocess.run(cmd, input=buf.getvalue(), text=True, capture_output=True, timeout=30)
    if proc.returncode != 0:
        raise ValueError(proc.stderr.strip() or "Erro no núcleo C++26")
    return json.loads(proc.stdout)


def _valor_descritor(row: Optional[Dict[str, Any]], base_monetaria: str) -> Optional[float]:
    if not row or row.get("estado_validade") != "calculavel":
        return None
    if base_monetaria == "brl_2017_ipca" and row.get("valor_real") is not None:
        return float(row["valor_real"])
    return float(row["valor_nominal"]) if row.get("valor_nominal") is not None else None


def listar_catalogo_dpa(db_url: str) -> Dict[str, Any]:
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM catalogo_descritores_dpa ORDER BY familia, id")
            descritores = cur.fetchall()
            cur.execute("SELECT * FROM deflatores_economicos ORDER BY ano_origem")
            deflatores = cur.fetchall()
            cur.execute("SELECT * FROM regionalizacoes ORDER BY id")
            regionalizacoes = cur.fetchall()
            cur.execute(
                """SELECT ano_referencia, descritor_id, estado_validade, COUNT(*) AS n
                   FROM descritores_dpa_municipais
                   WHERE base_monetaria = 'nominal'
                   GROUP BY ano_referencia, descritor_id, estado_validade
                   ORDER BY ano_referencia, descritor_id, estado_validade"""
            )
            cov_rows = cur.fetchall()
    cobertura: Dict[str, Dict[str, int]] = {}
    for r in cov_rows:
        key = f"{r['ano_referencia']}:{r['descritor_id']}"
        cobertura.setdefault(key, {})[r["estado_validade"]] = int(r["n"])
    return {
        "descritores": descritores,
        "deflatores": deflatores,
        "regionalizacoes": regionalizacoes,
        "cobertura": cobertura,
    }


def consultar_descritores_municipios(
    db_url: str,
    ano: int = 2017,
    modelo: str = "EPS-EXP-004",
    cfg: Optional[Dict[str, Any]] = None,
    codigo_ibge: Optional[str] = None,
) -> Dict[str, Any]:
    c = {**DEFAULT_DPA_CONFIG, **(cfg or {})}
    base_mon = c["base_monetaria"]
    desc_ids = [c["trab_id"], c["tec_id"], c["fis_id"], c["econ_desp_id"], c["econ_terra_id"]]

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            where_mun = "AND m.codigo_ibge = %s" if codigo_ibge else ""
            params_sql: List[Any] = [ano]
            if codigo_ibge:
                params_sql.append(codigo_ibge)
            cur.execute(
                f"""SELECT m.codigo_ibge, m.nome AS municipio, o.ano_referencia,
                           o.area_estabelecimentos_ha, o.pastagem_natural_ha, o.mata_natural_ha,
                           o.valor_producao_reais, o.estabelecimentos_total,
                           o.estabelecimentos_orientacao_tecnica, o.estabelecimentos_associados
                    FROM municipios m
                    JOIN observacoes_censitarias o ON o.codigo_ibge = m.codigo_ibge
                    WHERE o.ano_referencia = %s {where_mun}
                    ORDER BY m.codigo_ibge""",
                params_sql,
            )
            obs_rows = cur.fetchall()

            cur.execute(
                """SELECT codigo_ibge, descritor_id, numerador_bruto, denominador_bruto,
                          valor_nominal, valor_real, base_monetaria, deflator_fator,
                          estado_validade, eh_proxy, versao
                   FROM descritores_dpa_municipais
                   WHERE ano_referencia = %s AND descritor_id = ANY(%s)""",
                (ano, desc_ids),
            )
            d_rows = cur.fetchall()

    # Prefer requested base_monetaria, fallback to 'nominal' for non-monetary descriptors
    d_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for r in d_rows:
        key = (r["codigo_ibge"], r["descritor_id"])
        if r["base_monetaria"] == base_mon or (key not in d_map and r["base_monetaria"] == "nominal"):
            d_map[key] = r

    cpp_input = []
    for o in obs_rows:
        ibge = o["codigo_ibge"]
        cpp_input.append({
            **o,
            "d_trab": _valor_descritor(d_map.get((ibge, c["trab_id"])), base_mon),
            "d_tec": _valor_descritor(d_map.get((ibge, c["tec_id"])), base_mon),
            "d_fis": _valor_descritor(d_map.get((ibge, c["fis_id"])), base_mon),
            "d_econ_desp": _valor_descritor(d_map.get((ibge, c["econ_desp_id"])), base_mon),
            "d_econ_terra": _valor_descritor(d_map.get((ibge, c["econ_terra_id"])), base_mon),
        })

    eval_out = invoke_cpp_dpa_eval(cpp_input, modelo=modelo, cfg=c) if cpp_input else []
    eval_by_ibge = {}
    for ev in eval_out:
        eval_by_ibge.setdefault(ev["codigo_ibge"], []).append(ev)

    municipios_out = []
    for row in cpp_input:
        ibge = row["codigo_ibge"]
        desc_detail = {}
        for slot, did in [
            ("trabalho", c["trab_id"]),
            ("tecnologica", c["tec_id"]),
            ("fisica", c["fis_id"]),
            ("econ_despesa", c["econ_desp_id"]),
            ("econ_terra", c["econ_terra_id"]),
        ]:
            dr = d_map.get((ibge, did))
            desc_detail[slot] = {
                "descritor_id": did,
                "valor": _valor_descritor(dr, base_mon),
                "valor_nominal": float(dr["valor_nominal"]) if dr and dr["valor_nominal"] is not None else None,
                "valor_real": float(dr["valor_real"]) if dr and dr["valor_real"] is not None else None,
                "numerador_bruto": float(dr["numerador_bruto"]) if dr and dr["numerador_bruto"] is not None else None,
                "denominador_bruto": float(dr["denominador_bruto"]) if dr and dr["denominador_bruto"] is not None else None,
                "estado_validade": dr["estado_validade"] if dr else "ausente",
                "eh_proxy": bool(dr["eh_proxy"]) if dr else False,
            }
        evs = eval_by_ibge.get(ibge, [])
        municipios_out.append({
            "codigo_ibge": ibge,
            "municipio": row["municipio"],
            "ano_referencia": ano,
            "descritores": desc_detail,
            "avaliacao": evs[0] if (modelo != "ALL" and len(evs) == 1) else evs,
        })

    return {
        "ano_referencia": ano,
        "modelo": modelo,
        "base_monetaria": base_mon,
        "configuracao": c,
        "total_municipios": len(municipios_out),
        "municipios": municipios_out,
    }


def _stats_dist(vals: List[float]) -> Optional[Dict[str, float]]:
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "min": s[0],
        "p25": s[int(0.25 * (n - 1))],
        "mediana": statistics.median(s),
        "media": statistics.fmean(s),
        "p75": s[int(0.75 * (n - 1))],
        "max": s[-1],
    }


def consultar_regional_dpa(
    db_url: str,
    regionalizacao_id: str = "IBGE_RG_IMEDIATA_2017",
    ano: int = 2017,
    modelo: str = "EPS-EXP-004",
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Calcula os dois modos regionais distintos (Seção 5 de METIS-DIR-DPA-001):
    - Modo A: distribuição dos resultados municipais no recorte regional (com cobertura).
    - Modo B: região como unidade de análise (D_reg = SUM(X_m)/SUM(Y_m) e R_reg por totais primários).
    """
    c = {**DEFAULT_DPA_CONFIG, **(cfg or {})}
    base_mon = c["base_monetaria"]
    mun_data = consultar_descritores_municipios(db_url, ano=ano, modelo=modelo, cfg=c)
    mun_by_ibge = {m["codigo_ibge"]: m for m in mun_data["municipios"]}

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM regionalizacoes WHERE id = %s", (regionalizacao_id,))
            rz = cur.fetchone()
            if not rz:
                raise ValueError(f"Regionalização não encontrada: {regionalizacao_id}")
            cur.execute(
                """SELECT r.id AS regiao_id, r.nome AS regiao_nome, rm.codigo_ibge
                   FROM regioes r
                   JOIN regiao_municipios rm
                     ON rm.regionalizacao_id = r.regionalizacao_id AND rm.regiao_id = r.id
                   WHERE r.regionalizacao_id = %s
                   ORDER BY r.nome, rm.codigo_ibge""",
                (regionalizacao_id,),
            )
            reg_rows = cur.fetchall()
            cur.execute(
                """SELECT codigo_ibge, area_estabelecimentos_ha, pastagem_natural_ha, mata_natural_ha,
                          valor_producao_reais, estabelecimentos_total,
                          estabelecimentos_orientacao_tecnica, estabelecimentos_associados
                   FROM observacoes_censitarias WHERE ano_referencia = %s""",
                (ano,),
            )
            obs_by_ibge = {r["codigo_ibge"]: r for r in cur.fetchall()}

    grupos: Dict[str, Dict[str, Any]] = {}
    for rr in reg_rows:
        rid = rr["regiao_id"]
        if rid not in grupos:
            grupos[rid] = {"regiao_id": rid, "regiao_nome": rr["regiao_nome"], "municipios": []}
        grupos[rid]["municipios"].append(rr["codigo_ibge"])

    regioes_out = []
    for rid, g in grupos.items():
        ibges = g["municipios"]
        n_total = len(ibges)
        # Modo A: distribuição municipal
        r_vals, r_exp_vals, dr_vals = [], [], []
        desc_vals: Dict[str, List[float]] = {k: [] for k in ("trabalho", "tecnologica", "fisica", "econ_despesa", "econ_terra")}
        desc_cov: Dict[str, int] = {k: 0 for k in desc_vals}

        # Modo B: agregação aditiva primária
        soma_num = {k: 0.0 for k in desc_vals}
        soma_den = {k: 0.0 for k in desc_vals}
        n_elig_desc = {k: 0 for k in desc_vals}
        tot_eps = {
            "area_estabelecimentos_ha": 0.0, "pastagem_natural_ha": 0.0, "mata_natural_ha": 0.0,
            "valor_producao_reais": 0.0, "estabelecimentos_total": 0.0,
            "estabelecimentos_orientacao_tecnica": 0.0, "estabelecimentos_associados": 0.0,
        }
        n_elig_eps = 0

        for ibge in ibges:
            m = mun_by_ibge.get(ibge)
            if not m:
                continue
            ev = m["avaliacao"]
            if isinstance(ev, list):
                ev = ev[0] if ev else {}
            if ev.get("resiliencia") is not None:
                r_vals.append(float(ev["resiliencia"]))
            if ev.get("r_experimental") is not None:
                r_exp_vals.append(float(ev["r_experimental"]))
            if ev.get("delta_r") is not None:
                dr_vals.append(float(ev["delta_r"]))

            for slot in desc_vals:
                dinfo = m["descritores"][slot]
                if dinfo["estado_validade"] == "calculavel" and dinfo["valor"] is not None:
                    desc_vals[slot].append(float(dinfo["valor"]))
                    desc_cov[slot] += 1
                    if dinfo["numerador_bruto"] is not None and dinfo["denominador_bruto"] is not None:
                        fator = 1.0
                        if base_mon == "brl_2017_ipca" and dinfo["valor_nominal"] and dinfo["valor_real"]:
                            fator = dinfo["valor_real"] / dinfo["valor_nominal"]
                        soma_num[slot] += float(dinfo["numerador_bruto"]) * fator
                        soma_den[slot] += float(dinfo["denominador_bruto"])
                        n_elig_desc[slot] += 1

            obs = obs_by_ibge.get(ibge)
            if obs and all(obs[k] is not None for k in tot_eps):
                for k in tot_eps:
                    tot_eps[k] += float(obs[k])
                n_elig_eps += 1

        d_reg = {}
        for slot in desc_vals:
            if soma_den[slot] > 0 and n_elig_desc[slot] > 0:
                d_reg[slot] = {
                    "valor": soma_num[slot] / soma_den[slot],
                    "cobertura": f"{n_elig_desc[slot]}/{n_total}",
                    "parcial": n_elig_desc[slot] < n_total,
                }
            else:
                d_reg[slot] = {"valor": None, "cobertura": f"0/{n_total}", "parcial": True}

        modo_b_eps = None
        if modelo == "EPS-REF-001":
            modo_b_eps = {
                "status": "nao_definido_para_escala_regional",
                "observacao": "EPS-REF-001 usa percentis municipais q10/q90; não aplicar automaticamente à unidade regional (Seção 5).",
            }
        elif n_elig_eps > 0 and tot_eps["area_estabelecimentos_ha"] > 0 and tot_eps["estabelecimentos_total"] > 0:
            reg_row = {
                "codigo_ibge": rid,
                "municipio": g["regiao_nome"],
                "ano_referencia": str(ano),
                **tot_eps,
                "d_trab": d_reg["trabalho"]["valor"],
                "d_tec": d_reg["tecnologica"]["valor"],
                "d_fis": d_reg["fisica"]["valor"],
                "d_econ_desp": d_reg["econ_despesa"]["valor"],
                "d_econ_terra": d_reg["econ_terra"]["valor"],
            }
            ev_b = invoke_cpp_dpa_eval([reg_row], modelo=modelo, cfg=c)[0]
            modo_b_eps = {
                "status": ev_b["status_dpa"],
                "cobertura_eps": f"{n_elig_eps}/{n_total}",
                "parcial": n_elig_eps < n_total,
                "resiliencia_regiao": ev_b["resiliencia"],
                "r_experimental_regiao": ev_b["r_experimental"],
                "delta_r_regiao": ev_b["delta_r"],
                "produtiva_regiao": ev_b["produtiva"],
                "p_experimental_regiao": ev_b["p_experimental"],
            }

        regioes_out.append({
            "regiao_id": rid,
            "regiao_nome": g["regiao_nome"],
            "total_municipios": n_total,
            "modo_a_distribuicao_municipal": {
                "cobertura_r": f"{len(r_vals)}/{n_total}",
                "resiliencia": _stats_dist(r_vals),
                "r_experimental": _stats_dist(r_exp_vals),
                "delta_r": _stats_dist(dr_vals),
                "descritores": {k: {"cobertura": f"{desc_cov[k]}/{n_total}", **_stats_dist(desc_vals[k])} if desc_vals[k] else {"cobertura": f"0/{n_total}"} for k in desc_vals},
            },
            "modo_b_unidade_regional": {
                "nota_metodologica": "Calculado por totais primários agregados (D_reg = soma(X_m)/soma(Y_m)); nunca média simples das razões.",
                "descritores": d_reg,
                "eps": modo_b_eps,
            },
        })

    return {
        "regionalizacao": rz,
        "ano_referencia": ano,
        "modelo": modelo,
        "base_monetaria": base_mon,
        "total_regioes": len(regioes_out),
        "regioes": regioes_out,
    }


def salvar_cenario_dpa(db_url: str, nome: str, modelo: str, ano: int, cfg: Dict[str, Any]) -> Dict[str, Any]:
    c = {**DEFAULT_DPA_CONFIG, **cfg}
    payload = json.dumps({"nome": nome, "modelo": modelo, "ano": ano, "cfg": c}, sort_keys=True)
    h = hashlib.sha256(payload.encode()).hexdigest()
    cid = f"CEN-DPA-{h[:12]}"
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO cenarios_dpa
                   (id, nome, modelo_id, ano_referencia, base_monetaria, descritores_selecionados, pesos, parametros_k, parametros_modelo, hash_cenario)
                   VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s::jsonb,%s)
                   ON CONFLICT (id) DO NOTHING""",
                (
                    cid, nome, modelo, ano, c["base_monetaria"],
                    json.dumps({k: c[k] for k in ("trab_id", "tec_id", "fis_id", "econ_desp_id", "econ_terra_id")}),
                    json.dumps({k: c[k] for k in ("a_trab", "a_tec", "a_fis", "a_econ_desp", "a_econ_terra")}),
                    json.dumps({k: c[k] for k in ("k_trab", "k_tec", "k_fis", "k_econ_desp", "k_econ_terra")}),
                    json.dumps({k: c[k] for k in ("k_produtiva", "we", "wp", "ws", "lambda_interativo")}),
                    h,
                ),
            )
        conn.commit()
    return {"cenario_id": cid, "hash_cenario": h, "nome": nome, "modelo": modelo, "ano_referencia": ano}
