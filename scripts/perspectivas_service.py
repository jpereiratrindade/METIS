#!/usr/bin/env python3
"""
MÉTIS — Serviço de Perspectivas Analíticas e Investigação Cruzada (METIS-DIR-PERSP-001)
Opera por extensão aditiva sobre o acervo existente (IBGE, EPS, DPA, AdaptaBrasil, INMET, SIMAGRO),
preservando separação estrita entre Observação, Interpretação e Projeção.
"""

import hashlib
import json
import os
from datetime import datetime
from decimal import Decimal
import uuid

import psycopg
from psycopg.rows import dict_row

from dpa_service import consultar_descritores_municipios

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CATALOGO_PATH = os.path.join(REPO_ROOT, "data", "perspectivas", "catalogo_inicial.json")


class PerspectivaError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _json_safe(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value


def _sha256_json(obj: dict) -> str:
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sincronizar_catalogo_perspectivas(conn: psycopg.Connection, catalogo_path: str = CATALOGO_PATH) -> dict:
    """Sincroniza de forma idempotente o catálogo declarativo inicial no PostgreSQL."""
    if not os.path.isfile(catalogo_path):
        raise PerspectivaError("CATALOGO_AUSENTE", f"Catálogo não encontrado: {catalogo_path}")

    with open(catalogo_path, "r", encoding="utf-8") as f:
        catalogo = json.load(f)

    proveniencia = catalogo.get("proveniencia_bb_core", {})
    inseridas = 0
    atualizadas = 0

    with conn.cursor(row_factory=dict_row) as cur:
        for p in catalogo.get("perspectivas", []):
            sha = _sha256_json(p)
            cur.execute("SELECT assinatura_sha256 FROM perspectivas_analiticas WHERE id = %s;", (p["id"],))
            row = cur.fetchone()
            if row and row["assinatura_sha256"] == sha:
                continue

            cur.execute(
                """
                INSERT INTO perspectivas_analiticas (
                    id, versao, nome, subtitulo, identidade_conceitual,
                    referencias_bibliograficas, variaveis_observaveis, hipoteses_mecanismos,
                    escalas, metodos_investigativos, possibilidades_projecao,
                    limitacoes_incertezas, dimensao_educacao, proveniencia_bb_core,
                    adesao_institucional, assinatura_sha256, atualizado_em
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s::jsonb, %s::jsonb, %s::jsonb,
                    %s::jsonb, %s::jsonb, %s::jsonb,
                    %s::jsonb, %s::jsonb, %s::jsonb,
                    FALSE, %s, CURRENT_TIMESTAMP
                )
                ON CONFLICT (id) DO UPDATE SET
                    versao = EXCLUDED.versao,
                    nome = EXCLUDED.nome,
                    subtitulo = EXCLUDED.subtitulo,
                    identidade_conceitual = EXCLUDED.identidade_conceitual,
                    referencias_bibliograficas = EXCLUDED.referencias_bibliograficas,
                    variaveis_observaveis = EXCLUDED.variaveis_observaveis,
                    hipoteses_mecanismos = EXCLUDED.hipoteses_mecanismos,
                    escalas = EXCLUDED.escalas,
                    metodos_investigativos = EXCLUDED.metodos_investigativos,
                    possibilidades_projecao = EXCLUDED.possibilidades_projecao,
                    limitacoes_incertezas = EXCLUDED.limitacoes_incertezas,
                    dimensao_educacao = EXCLUDED.dimensao_educacao,
                    proveniencia_bb_core = EXCLUDED.proveniencia_bb_core,
                    assinatura_sha256 = EXCLUDED.assinatura_sha256,
                    atualizado_em = CURRENT_TIMESTAMP;
                """,
                (
                    p["id"],
                    p.get("versao", "0.1.0"),
                    p["nome"],
                    p.get("subtitulo", ""),
                    p["identidade_conceitual"],
                    json.dumps(p.get("referencias_bibliograficas", []), ensure_ascii=False),
                    json.dumps(p.get("variaveis_observaveis", []), ensure_ascii=False),
                    json.dumps(p.get("hipoteses_mecanismos", []), ensure_ascii=False),
                    json.dumps(p.get("escalas", {}), ensure_ascii=False),
                    json.dumps(p.get("metodos_investigativos", []), ensure_ascii=False),
                    json.dumps(p.get("possibilidades_projecao", []), ensure_ascii=False),
                    json.dumps(p.get("limitacoes_incertezas", []), ensure_ascii=False),
                    json.dumps(p.get("dimensao_educacao", {}), ensure_ascii=False),
                    json.dumps(proveniencia, ensure_ascii=False),
                    sha,
                ),
            )
            cur.execute("DELETE FROM perspectivas_eixos WHERE perspectiva_id = %s;", (p["id"],))
            for e in p.get("eixos", []):
                cur.execute(
                    """
                    INSERT INTO perspectivas_eixos (perspectiva_id, eixo_id, enfoque)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (perspectiva_id, eixo_id) DO UPDATE SET enfoque = EXCLUDED.enfoque;
                    """,
                    (p["id"], e["eixo_id"], e.get("enfoque", "")),
                )
            if row:
                atualizadas += 1
            else:
                inseridas += 1

        for q in catalogo.get("questoes_investigacao", []):
            cur.execute(
                """
                INSERT INTO questoes_investigacao (
                    id, perspectiva_id, titulo, pergunta, escala_pertinente,
                    observacao_requerida, interpretacao_guia, projecao_possivel,
                    avaliacao_presenca_metis
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s::jsonb, %s, %s, %s::jsonb
                )
                ON CONFLICT (id) DO UPDATE SET
                    perspectiva_id = EXCLUDED.perspectiva_id,
                    titulo = EXCLUDED.titulo,
                    pergunta = EXCLUDED.pergunta,
                    escala_pertinente = EXCLUDED.escala_pertinente,
                    observacao_requerida = EXCLUDED.observacao_requerida,
                    interpretacao_guia = EXCLUDED.interpretacao_guia,
                    projecao_possivel = EXCLUDED.projecao_possivel,
                    avaliacao_presenca_metis = EXCLUDED.avaliacao_presenca_metis;
                """,
                (
                    q["id"],
                    q["perspectiva_id"],
                    q["titulo"],
                    q["pergunta"],
                    q["escala_pertinente"],
                    json.dumps(q.get("observacao_requerida", []), ensure_ascii=False),
                    q["interpretacao_guia"],
                    q["projecao_possivel"],
                    json.dumps(q.get("avaliacao_presenca_metis", {}), ensure_ascii=False),
                ),
            )
            cur.execute("DELETE FROM questoes_eixos WHERE questao_id = %s;", (q["id"],))
            for eixo_id in q.get("eixos", []):
                cur.execute(
                    """
                    INSERT INTO questoes_eixos (questao_id, eixo_id)
                    VALUES (%s, %s) ON CONFLICT DO NOTHING;
                    """,
                    (q["id"], eixo_id),
                )

        for r in catalogo.get("relacoes_perspectivas", []):
            cur.execute(
                """
                INSERT INTO relacoes_perspectivas (
                    id, perspectiva_origem_id, perspectiva_destino_id, tipo_relacao,
                    contexto_territorial, proposicao, fundamentacao, atribuicao,
                    revisavel, contestavel
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    tipo_relacao = EXCLUDED.tipo_relacao,
                    contexto_territorial = EXCLUDED.contexto_territorial,
                    proposicao = EXCLUDED.proposicao,
                    fundamentacao = EXCLUDED.fundamentacao,
                    atribuicao = EXCLUDED.atribuicao,
                    revisavel = EXCLUDED.revisavel,
                    contestavel = EXCLUDED.contestavel;
                """,
                (
                    r["id"],
                    r["perspectiva_origem_id"],
                    r["perspectiva_destino_id"],
                    r["tipo_relacao"],
                    r["contexto_territorial"],
                    r["proposicao"],
                    r["fundamentacao"],
                    r["atribuicao"],
                    bool(r.get("revisavel", True)),
                    bool(r.get("contestavel", True)),
                ),
            )

    conn.commit()
    return {"inseridas": inseridas, "atualizadas": atualizadas}


def _assegurar_catalogo(conn: psycopg.Connection) -> None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT COUNT(*) AS qtd FROM perspectivas_analiticas;")
        qtd = cur.fetchone()["qtd"]
    if qtd == 0:
        sincronizar_catalogo_perspectivas(conn)


def listar_perspectivas(db_url: str, eixo_id: str | None = None) -> dict:
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        _assegurar_catalogo(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, ordem, nome, espaco_analise, possibilidades_projecao
                FROM eixos_tematicos ORDER BY ordem;
                """
            )
            eixos = cur.fetchall()

            if eixo_id:
                cur.execute(
                    """
                    SELECT DISTINCT p.*
                    FROM perspectivas_analiticas p
                    JOIN perspectivas_eixos pe ON pe.perspectiva_id = p.id
                    WHERE pe.eixo_id = %s
                    ORDER BY p.nome;
                    """,
                    (eixo_id,),
                )
            else:
                cur.execute("SELECT * FROM perspectivas_analiticas ORDER BY nome;")
            perspectivas = cur.fetchall()

            for p in perspectivas:
                cur.execute(
                    """
                    SELECT pe.eixo_id, et.nome AS eixo_nome, pe.enfoque
                    FROM perspectivas_eixos pe
                    JOIN eixos_tematicos et ON et.id = pe.eixo_id
                    WHERE pe.perspectiva_id = %s
                    ORDER BY et.ordem;
                    """,
                    (p["id"],),
                )
                p["eixos"] = cur.fetchall()

                cur.execute(
                    """
                    SELECT q.id, q.titulo, q.escala_pertinente,
                           q.avaliacao_presenca_metis->>'pertinencia_conceitual' AS pertinencia_conceitual,
                           q.avaliacao_presenca_metis->>'suficiencia_evidencias' AS suficiencia_evidencias
                    FROM questoes_investigacao q
                    WHERE q.perspectiva_id = %s
                    ORDER BY q.id;
                    """,
                    (p["id"],),
                )
                p["questoes_resumo"] = cur.fetchall()

            cur.execute(
                """
                SELECT r.*, po.nome AS origem_nome, pd.nome AS destino_nome
                FROM relacoes_perspectivas r
                JOIN perspectivas_analiticas po ON po.id = r.perspectiva_origem_id
                JOIN perspectivas_analiticas pd ON pd.id = r.perspectiva_destino_id
                ORDER BY r.id;
                """
            )
            relacoes = cur.fetchall()

    return _json_safe(
        {
            "diretriz": "METIS-DIR-PERSP-001",
            "nota_epistemica": (
                "As perspectivas analíticas são objetos científicos experimentais e não implicam adesão "
                "institucional, validação automática ou ranqueamento entre municípios."
            ),
            "eixos_tematicos": eixos,
            "perspectivas": perspectivas,
            "relacoes_perspectivas": relacoes,
        }
    )


def obter_perspectiva(db_url: str, perspectiva_id: str) -> dict:
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        _assegurar_catalogo(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM perspectivas_analiticas WHERE id = %s;", (perspectiva_id,))
            p = cur.fetchone()
            if not p:
                raise PerspectivaError("PERSPECTIVA_NAO_ENCONTRADA", f"Perspectiva '{perspectiva_id}' não encontrada.")

            cur.execute(
                """
                SELECT pe.eixo_id, et.nome AS eixo_nome, et.espaco_analise, pe.enfoque
                FROM perspectivas_eixos pe
                JOIN eixos_tematicos et ON et.id = pe.eixo_id
                WHERE pe.perspectiva_id = %s
                ORDER BY et.ordem;
                """,
                (perspectiva_id,),
            )
            p["eixos"] = cur.fetchall()

            cur.execute("SELECT * FROM questoes_investigacao WHERE perspectiva_id = %s ORDER BY id;", (perspectiva_id,))
            questoes = cur.fetchall()
            for q in questoes:
                cur.execute("SELECT eixo_id FROM questoes_eixos WHERE questao_id = %s ORDER BY eixo_id;", (q["id"],))
                q["eixos"] = [r["eixo_id"] for r in cur.fetchall()]
            p["questoes_investigacao"] = questoes

            cur.execute(
                """
                SELECT r.*, po.nome AS origem_nome, pd.nome AS destino_nome
                FROM relacoes_perspectivas r
                JOIN perspectivas_analiticas po ON po.id = r.perspectiva_origem_id
                JOIN perspectivas_analiticas pd ON pd.id = r.perspectiva_destino_id
                WHERE r.perspectiva_origem_id = %s OR r.perspectiva_destino_id = %s
                ORDER BY r.id;
                """,
                (perspectiva_id, perspectiva_id),
            )
            p["relacoes"] = cur.fetchall()

    return _json_safe(p)


def investigar_cruzado(
    db_url: str,
    perspectiva_id: str,
    questao_id: str | None = None,
    codigo_ibge: str | None = None,
    ano: int = 2017,
    modelo: str | None = None,
    incluir_dpa: bool = True,
) -> dict:
    """
    Investigação cruzada sob separação estrita:
    Observação (dados reais no MÉTIS) | Interpretação (perspectiva + lacunas) | Projeção (possibilidades e limites).
    Não força cálculo de R quando `modelo` não é solicitado.
    """
    persp = obter_perspectiva(db_url, perspectiva_id)
    questoes = persp.get("questoes_investigacao", [])
    questao = None
    if questao_id:
        for q in questoes:
            if q["id"] == questao_id:
                questao = q
                break
        if not questao:
            raise PerspectivaError("QUESTAO_NAO_ENCONTRADA", f"Questão '{questao_id}' não pertence à perspectiva '{perspectiva_id}'.")
    elif questoes:
        questao = questoes[0]

    observacao_territorial = {
        "escopo": "estadual_rs" if not codigo_ibge else "municipal",
        "ano_referencia": ano,
        "municipio": None,
        "censo_agropecuario": None,
        "modelo_eps": None,
        "instrumento_dpa": None,
        "evidencias_climaticas": None,
    }

    if codigo_ibge:
        with psycopg.connect(db_url, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT codigo_ibge, nome, uf FROM municipios WHERE codigo_ibge = %s;",
                    (codigo_ibge,),
                )
                muni = cur.fetchone()
                if not muni:
                    raise PerspectivaError("MUNICIPIO_NAO_ENCONTRADO", f"Município '{codigo_ibge}' não encontrado.")
                observacao_territorial["municipio"] = muni

                cur.execute(
                    """
                    SELECT ano_referencia,
                           area_estabelecimentos_ha,
                           pastagem_natural_ha,
                           mata_natural_ha,
                           CASE
                               WHEN area_estabelecimentos_ha > 0
                               THEN (COALESCE(pastagem_natural_ha, 0) + COALESCE(mata_natural_ha, 0)) / area_estabelecimentos_ha
                               ELSE NULL
                           END AS cobertura_vegetal_natural,
                           valor_producao_reais,
                           estabelecimentos_total,
                           estabelecimentos_orientacao_tecnica,
                           estabelecimentos_associados,
                           status_observacao
                    FROM observacoes_censitarias
                    WHERE codigo_ibge = %s AND ano_referencia = %s;
                    """,
                    (codigo_ibge, ano),
                )
                observacao_territorial["censo_agropecuario"] = cur.fetchone()

                if modelo:
                    cur.execute(
                        """
                        SELECT e.modelo_id,
                               r.resiliencia AS r_score,
                               r.ecologica_multiplicador AS e_score,
                               r.produtiva AS p_score,
                               r.social AS s_score,
                               r.status AS diagnostico
                        FROM resultados_experimentais r
                        JOIN execucoes_experimentais e ON e.id = r.execucao_id
                        WHERE r.codigo_ibge = %s AND e.modelo_id = %s AND e.ano_referencia = %s
                        ORDER BY r.criado_em DESC LIMIT 1;
                        """,
                        (codigo_ibge, modelo, ano),
                    )
                    observacao_territorial["modelo_eps"] = cur.fetchone()

                cur.execute(
                    """
                    SELECT COUNT(*) AS total_episodios
                    FROM episodios_investigacao WHERE codigo_ibge = %s;
                    """,
                    (codigo_ibge,),
                )
                ep_count = cur.fetchone()["total_episodios"]

                cur.execute(
                    """
                    SELECT COUNT(*) AS avisos_inmet
                    FROM vw_municipios_avisos_inmet
                    WHERE codigo_ibge = %s AND estado_vigencia = 'vigente';
                    """,
                    (codigo_ibge,),
                )
                inmet_vig = cur.fetchone()["avisos_inmet"]
                observacao_territorial["evidencias_climaticas"] = {
                    "episodios_investigacao_total": ep_count,
                    "avisos_inmet_vigentes": inmet_vig,
                }

        if incluir_dpa or (modelo and not observacao_territorial["modelo_eps"]):
            try:
                dpa_res = consultar_descritores_municipios(
                    db_url,
                    ano=ano,
                    modelo=modelo or "EPS-EXP-004",
                    codigo_ibge=codigo_ibge,
                )
                itens = dpa_res.get("municipios", [])
                if itens:
                    if incluir_dpa:
                        observacao_territorial["instrumento_dpa"] = {
                            "nota": "Instrumento analítico mobilizado sem adesão automática ao modelo.",
                            "descritores": itens[0].get("descritores", {}),
                        }
                    if modelo and not observacao_territorial["modelo_eps"]:
                        av_m = (itens[0].get("avaliacao") or {})
                        if "resiliencia" in av_m:
                            observacao_territorial["modelo_eps"] = {
                                "modelo_id": modelo,
                                "r_score": av_m.get("resiliencia"),
                                "e_score": av_m.get("ecologica"),
                                "p_score": av_m.get("produtiva"),
                                "s_score": av_m.get("social"),
                                "diagnostico": av_m.get("status", "calculado_cpp26"),
                            }
            except Exception as exc:
                if incluir_dpa:
                    observacao_territorial["instrumento_dpa"] = {"indisponivel": str(exc)}

    avaliacao = (questao or {}).get("avaliacao_presenca_metis", {})
    return _json_safe(
        {
            "diretriz": "METIS-DIR-PERSP-001",
            "separacao_epistemica": {
                "observacao": observacao_territorial,
                "interpretacao": {
                    "perspectiva_id": persp["id"],
                    "perspectiva_nome": persp["nome"],
                    "questao": {
                        "id": questao["id"],
                        "titulo": questao["titulo"],
                        "pergunta": questao["pergunta"],
                        "guia_interpretativo": questao["interpretacao_guia"],
                    } if questao else None,
                    "hipoteses_mecanismos": persp.get("hipoteses_mecanismos", []),
                    "avaliacao_presenca_metis": avaliacao,
                    "limitacoes_incertezas": persp.get("limitacoes_incertezas", []),
                },
                "projecao": {
                    "projecao_possivel_na_questao": (questao or {}).get("projecao_possivel"),
                    "possibilidades_da_perspectiva": persp.get("possibilidades_projecao", []),
                    "estatuto_epistemico": (
                        "Exploratório: distingue sensibilidade paramétrica de projeção causal. "
                        "Nenhuma projeção aqui apresentada constitui previsão validada."
                    ),
                },
            },
            "relacoes_cruzadas": persp.get("relacoes", []),
        }
    )


def confrontar_perspectivas(db_url: str, eixo_id: str | None = None) -> dict:
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        _assegurar_catalogo(conn)
        with conn.cursor() as cur:
            if eixo_id:
                cur.execute(
                    """
                    SELECT DISTINCT r.*, po.nome AS origem_nome, pd.nome AS destino_nome
                    FROM relacoes_perspectivas r
                    JOIN perspectivas_analiticas po ON po.id = r.perspectiva_origem_id
                    JOIN perspectivas_analiticas pd ON pd.id = r.perspectiva_destino_id
                    JOIN perspectivas_eixos pe ON pe.perspectiva_id IN (r.perspectiva_origem_id, r.perspectiva_destino_id)
                    WHERE pe.eixo_id = %s
                    ORDER BY r.id;
                    """,
                    (eixo_id,),
                )
            else:
                cur.execute(
                    """
                    SELECT r.*, po.nome AS origem_nome, pd.nome AS destino_nome
                    FROM relacoes_perspectivas r
                    JOIN perspectivas_analiticas po ON po.id = r.perspectiva_origem_id
                    JOIN perspectivas_analiticas pd ON pd.id = r.perspectiva_destino_id
                    ORDER BY r.id;
                    """
                )
            relacoes = cur.fetchall()

    return _json_safe(
        {
            "diretriz": "METIS-DIR-PERSP-001",
            "estatuto": "Proposições fundamentadas, contextualizadas, revisáveis e contestáveis (sem hierarquia de superioridade).",
            "eixo_filtro": eixo_id,
            "relacoes": relacoes,
        }
    )
