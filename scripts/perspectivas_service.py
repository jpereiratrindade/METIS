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


_FISICA_UNIDADES = {
    "fis_arroz_t_ha": ("Arroz em casca", "t/ha"),
    "fis_feijao_preto_t_ha": ("Feijão preto em grão", "t/ha"),
    "fis_fumo_t_ha": ("Fumo em folha seca", "t/ha"),
    "fis_leite_l_vaca": ("Leite de vaca", "litros/vaca"),
    "fis_mandioca_t_ha": ("Mandioca", "t/ha"),
    "fis_milho_t_ha": ("Milho em grão", "t/ha"),
    "fis_soja_t_ha": ("Soja em grão", "t/ha"),
    "fis_trigo_t_ha": ("Trigo em grão", "t/ha"),
}


def _delta_metric(v2006, v2017):
    if v2006 is None or v2017 is None:
        return {"delta_abs": None, "delta_pct": None}
    v06 = float(v2006)
    v17 = float(v2017)
    d_abs = v17 - v06
    d_pct = ((v17 - v06) / abs(v06) * 100.0) if abs(v06) > 1e-12 else None
    return {"delta_abs": d_abs, "delta_pct": d_pct}


def investigar_modernizacao_ecologica(
    db_url: str,
    codigo_ibge: str,
    fis_id: str = "fis_soja_t_ha",
    modelo: str | None = None,
) -> dict:
    """
    Bancada funcional da perspectiva Modernização Ecológica (2006 vs 2017).
    Reutiliza dpa_service (núcleo C++26) e observacoes_censitarias sem duplicar cálculos.
    """
    if fis_id not in _FISICA_UNIDADES:
        raise PerspectivaError("FIS_ID_INVALIDO", f"Descritor físico inválido: {fis_id}")

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT codigo_ibge, nome, uf FROM municipios WHERE codigo_ibge = %s;", (codigo_ibge,))
            muni = cur.fetchone()
            if not muni:
                raise PerspectivaError("MUNICIPIO_NAO_ENCONTRADO", f"Município '{codigo_ibge}' não encontrado.")

            cur.execute(
                """
                SELECT ano_referencia, area_estabelecimentos_ha, pastagem_natural_ha, mata_natural_ha,
                       CASE WHEN area_estabelecimentos_ha > 0
                            THEN (COALESCE(pastagem_natural_ha, 0) + COALESCE(mata_natural_ha, 0)) / area_estabelecimentos_ha
                            ELSE NULL END AS cobertura_vegetal_natural,
                       valor_producao_reais, estabelecimentos_total,
                       estabelecimentos_orientacao_tecnica, estabelecimentos_associados, status_observacao
                FROM observacoes_censitarias
                WHERE codigo_ibge = %s AND ano_referencia IN (2006, 2017)
                ORDER BY ano_referencia;
                """,
                (codigo_ibge,),
            )
            censo_por_ano = {int(r["ano_referencia"]): r for r in cur.fetchall()}

    dpa_cfg = {"fis_id": fis_id, "base_monetaria": "real_2017"}
    modelo_eval = modelo or "EPS-EXP-004"
    dpa_2006 = consultar_descritores_municipios(db_url, ano=2006, modelo=modelo_eval, cfg=dpa_cfg, codigo_ibge=codigo_ibge)
    dpa_2017 = consultar_descritores_municipios(db_url, ano=2017, modelo=modelo_eval, cfg=dpa_cfg, codigo_ibge=codigo_ibge)

    m06 = (dpa_2006.get("municipios") or [{}])[0]
    m17 = (dpa_2017.get("municipios") or [{}])[0]
    desc06 = m06.get("descritores", {})
    desc17 = m17.get("descritores", {})

    fis_nome, fis_unid = _FISICA_UNIDADES[fis_id]
    definicoes = [
        ("trabalho", "Produtividade do trabalho (V*/L)", "R$/pessoa (IPCA 2017)", "IBGE/SIDRA DPA"),
        ("tecnologica", "Produtividade tecnológica (V*/M)", "R$/trator (IPCA 2017)", "IBGE/SIDRA DPA (proxy)"),
        ("econ_despesa", "Produtividade econômica — margem (V/G)", "razão V/G (adimensional)", "IBGE/SIDRA DPA"),
        ("econ_terra", "Produtividade econômica — terra (V*/A)", "R$/ha (IPCA 2017)", "IBGE/SIDRA DPA"),
        ("fisica", f"Produtividade física — {fis_nome}", fis_unid, "IBGE/SIDRA PAM/PPM/Censo"),
    ]

    indicadores = []
    lacunas_identificadas = []
    for chave, rotulo, unidade, fonte in definicoes:
        d06 = desc06.get(chave, {})
        d17 = desc17.get(chave, {})
        v06 = d06.get("valor_real") if d06.get("estado_validade") == "calculavel" else None
        v17 = d17.get("valor_real") if d17.get("estado_validade") == "calculavel" else None
        est06 = d06.get("estado_validade", "ausente")
        est17 = d17.get("estado_validade", "ausente")
        comparavel = (est06 == "calculavel" and est17 == "calculavel")
        if not comparavel:
            lacunas_identificadas.append(f"{rotulo}: não comparável entre 2006 ({est06}) e 2017 ({est17}).")
        if d06.get("eh_proxy") or d17.get("eh_proxy"):
            lacunas_identificadas.append(f"{rotulo}: utiliza variável proxy (não mede diretamente o fenômeno completo).")
        delta = _delta_metric(v06, v17)
        indicadores.append(
            {
                "chave": chave,
                "rotulo": rotulo,
                "unidade": unidade,
                "fonte": fonte,
                "eh_proxy": bool(d06.get("eh_proxy") or d17.get("eh_proxy")),
                "comparavel_2006_2017": comparavel,
                "ano_2006": {"valor": v06, "estado": est06, "numerador": d06.get("numerador_bruto"), "denominador": d06.get("denominador_bruto")},
                "ano_2017": {"valor": v17, "estado": est17, "numerador": d17.get("numerador_bruto"), "denominador": d17.get("denominador_bruto")},
                **delta,
            }
        )

    c06 = censo_por_ano.get(2006, {})
    c17 = censo_por_ano.get(2017, {})

    def _uso(c):
        area = float(c["area_estabelecimentos_ha"]) if c.get("area_estabelecimentos_ha") is not None else None
        past = float(c["pastagem_natural_ha"]) if c.get("pastagem_natural_ha") is not None else None
        mata = float(c["mata_natural_ha"]) if c.get("mata_natural_ha") is not None else None
        cob = float(c["cobertura_vegetal_natural"]) if c.get("cobertura_vegetal_natural") is not None else None
        outras = (area - (past or 0.0) - (mata or 0.0)) if area is not None else None
        if outras is not None and outras < 0:
            outras = 0.0
        return {
            "area_estabelecimentos_ha": area,
            "pastagem_natural_ha": past,
            "mata_natural_ha": mata,
            "outras_areas_ha": outras,
            "cobertura_vegetal_natural": cob,
            "cobertura_pct": (cob * 100.0) if cob is not None else None,
        }

    uso06 = _uso(c06)
    uso17 = _uso(c17)
    delta_cob = _delta_metric(uso06["cobertura_pct"], uso17["cobertura_pct"])
    delta_area = _delta_metric(uso06["area_estabelecimentos_ha"], uso17["area_estabelecimentos_ha"])

    # Leitura analítica exploratória (estritamente não-causal)
    sinais_observados = []
    if delta_cob["delta_abs"] is not None:
        direcao_e = "retração" if delta_cob["delta_abs"] < -0.5 else ("expansão" if delta_cob["delta_abs"] > 0.5 else "estabilidade")
        sinais_observados.append(
            f"Cobertura vegetal natural apresentou {direcao_e} de {delta_cob['delta_abs']:+.2f} pontos percentuais (de {uso06['cobertura_pct']:.1f}% para {uso17['cobertura_pct']:.1f}%)."
        )
    ind_tec = next((x for x in indicadores if x["chave"] == "tecnologica"), None)
    ind_vg = next((x for x in indicadores if x["chave"] == "econ_despesa"), None)
    if ind_tec and ind_tec["delta_pct"] is not None:
        sinais_observados.append(f"Produtividade tecnológica proxy (V*/M) variou {ind_tec['delta_pct']:+.1f}% em termos reais (IPCA 2017).")
    if ind_vg and ind_vg["delta_pct"] is not None:
        sinais_observados.append(f"Razão produção/despesas (V/G) variou {ind_vg['delta_pct']:+.1f}% entre 2006 e 2017.")

    modelo_eps_obs = None
    if modelo:
        if modelo == "EPS-REF-001":
            with psycopg.connect(db_url, row_factory=dict_row) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT e.ano_referencia, r.resiliencia AS r, r.ecologica_multiplicador AS e,
                               r.produtiva AS p, r.social AS s
                        FROM resultados_experimentais r
                        JOIN execucoes_experimentais e ON e.id = r.execucao_id
                        WHERE r.codigo_ibge = %s AND e.modelo_id = 'EPS-REF-001'
                          AND e.ano_referencia IN (2006, 2017)
                          AND e.modelo_versao = '0.2.0'
                        ORDER BY e.ano_referencia, r.criado_em DESC;
                        """,
                        (codigo_ibge,),
                    )
                    por_ano = {int(row["ano_referencia"]): row for row in cur.fetchall()}
            r06 = por_ano.get(2006, {})
            r17 = por_ano.get(2017, {})
            modelo_eps_obs = {
                "modelo_id": modelo,
                "ano_2006": {"r": r06.get("r"), "e": r06.get("e"), "p": r06.get("p"), "s": r06.get("s")},
                "ano_2017": {"r": r17.get("r"), "e": r17.get("e"), "p": r17.get("p"), "s": r17.get("s")},
            }
        else:
            av06 = m06.get("avaliacao") or {}
            av17 = m17.get("avaliacao") or {}
            modelo_eps_obs = {
                "modelo_id": modelo,
                "ano_2006": {"r": av06.get("resiliencia"), "e": av06.get("ecologica"), "p": av06.get("produtiva"), "s": av06.get("social")},
                "ano_2017": {"r": av17.get("resiliencia"), "e": av17.get("ecologica"), "p": av17.get("produtiva"), "s": av17.get("social")},
            }

    return _json_safe(
        {
            "diretriz": "METIS-DIR-PERSP-001",
            "perspectiva_id": "PERSP-MOD-ECOLOGICA",
            "municipio": muni,
            "fis_id": fis_id,
            "base_monetaria": "real_2017 (deflacionada IPCA 2006->2017)",
            "observacao": {
                "indicadores_dpa": indicadores,
                "uso_terra_cobertura": {
                    "ano_2006": uso06,
                    "ano_2017": uso17,
                    "delta_cobertura_pp": delta_cob["delta_abs"],
                    "delta_cobertura_pct": delta_cob["delta_pct"],
                    "delta_area_ha": delta_area["delta_abs"],
                    "delta_area_pct": delta_area["delta_pct"],
                },
                "modelo_eps_opcional": modelo_eps_obs,
            },
            "leitura_analitica_nao_causal": {
                "estatuto": "Observação comparada 2006–2017; NÃO constitui prova de causalidade nem projeção validada.",
                "sinais_observados": sinais_observados,
            },
            "auditoria_dados_e_lacunas": {
                "lacunas_identificadas_na_consulta": sorted(set(lacunas_identificadas)),
                "questoes_sem_condicoes_de_resposta": [
                    "Balanço energético (consumo de combustíveis fósseis, eletricidade e bioenergia).",
                    "Emissões líquidas de gases de efeito estufa (GEE) e estoque de carbono no solo.",
                    "Distinção entre intensificação poupadora de terra e efeito rebote (causalidade).",
                    "Qualidade ecológica/florística das áreas de pastagem e mata natural.",
                ],
            },
        }
    )
