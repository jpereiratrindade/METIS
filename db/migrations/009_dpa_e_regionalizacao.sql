-- MÉTIS — Migração 009: Regionalizações Versionadas e Catálogo Experimental DPA
-- Referências: METIS-DIR-DPA-001 v0.1.0 e Complementação (27/11/2026)

-- 1. Estrutura genérica e versionada de regionalizações (município permanece como unidade fundamental)
CREATE TABLE IF NOT EXISTS regionalizacoes (
    id VARCHAR(64) PRIMARY KEY,
    nome VARCHAR(160) NOT NULL,
    tipo VARCHAR(40) NOT NULL, -- 'oficial_ibge', 'planejamento', 'experimental'
    natureza_temporal VARCHAR(40) NOT NULL DEFAULT 'fixa_retrospectiva', -- 'fixa_retrospectiva' | 'historica'
    versao VARCHAR(30) NOT NULL,
    fonte VARCHAR(160) NOT NULL,
    descricao TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS regioes (
    regionalizacao_id VARCHAR(64) NOT NULL REFERENCES regionalizacoes(id) ON DELETE CASCADE,
    id VARCHAR(64) NOT NULL,
    codigo_oficial VARCHAR(32) NOT NULL,
    nome VARCHAR(160) NOT NULL,
    uf VARCHAR(2) NOT NULL DEFAULT 'RS',
    PRIMARY KEY (regionalizacao_id, id)
);

CREATE TABLE IF NOT EXISTS regiao_municipios (
    regionalizacao_id VARCHAR(64) NOT NULL,
    regiao_id VARCHAR(64) NOT NULL,
    codigo_ibge VARCHAR(7) NOT NULL REFERENCES municipios(codigo_ibge) ON DELETE RESTRICT,
    vigencia_inicio INTEGER,
    vigencia_fim INTEGER,
    PRIMARY KEY (regionalizacao_id, codigo_ibge),
    CONSTRAINT fk_regiao_mun_regiao FOREIGN KEY (regionalizacao_id, regiao_id)
        REFERENCES regioes(regionalizacao_id, id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_regiao_mun_regiao ON regiao_municipios(regionalizacao_id, regiao_id);

-- 2. Deflatores econômicos parametrizados (valores nominais são sempre preservados)
CREATE TABLE IF NOT EXISTS deflatores_economicos (
    id VARCHAR(64) PRIMARY KEY,
    ano_origem INTEGER NOT NULL,
    ano_base INTEGER NOT NULL,
    indice VARCHAR(40) NOT NULL,
    fator DOUBLE PRECISION NOT NULL CHECK (fator > 0),
    fonte VARCHAR(160) NOT NULL,
    metodologia TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_deflator_ano_indice UNIQUE (ano_origem, ano_base, indice)
);

-- 3. Catálogo extensível de descritores de produtividade (DPA)
CREATE TABLE IF NOT EXISTS catalogo_descritores_dpa (
    id VARCHAR(64) PRIMARY KEY,
    familia VARCHAR(30) NOT NULL, -- 'trabalho', 'tecnologica', 'economica', 'fisica'
    nome VARCHAR(160) NOT NULL,
    formula VARCHAR(160) NOT NULL,
    unidade VARCHAR(60) NOT NULL,
    atividade VARCHAR(80) NOT NULL DEFAULT 'agropecuaria_total',
    eh_proxy BOOLEAN NOT NULL DEFAULT FALSE,
    dupla_representacao_p BOOLEAN NOT NULL DEFAULT FALSE,
    monetario BOOLEAN NOT NULL DEFAULT FALSE,
    numerador_codigo VARCHAR(80) NOT NULL,
    denominador_codigo VARCHAR(80) NOT NULL,
    comparabilidade_2006_2017 VARCHAR(40) NOT NULL DEFAULT 'comparavel',
    k_padrao DOUBLE PRECISION NOT NULL DEFAULT 1.0 CHECK (k_padrao > 0),
    descricao TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Observações brutas SIDRA/IBGE para variáveis DPA (sem imputar ausência/sigilo como zero)
CREATE TABLE IF NOT EXISTS observacoes_dpa_variaveis (
    id BIGSERIAL PRIMARY KEY,
    codigo_ibge VARCHAR(7) NOT NULL REFERENCES municipios(codigo_ibge) ON DELETE RESTRICT,
    ano_referencia INTEGER NOT NULL,
    variavel_codigo VARCHAR(80) NOT NULL,
    atividade VARCHAR(80) NOT NULL DEFAULT 'agropecuaria_total',
    valor DOUBLE PRECISION,
    unidade VARCHAR(60) NOT NULL,
    estado_dado VARCHAR(30) NOT NULL, -- 'valido', 'ausente', 'suprimido', 'incompativel', 'inconsistente'
    tabela_sidra VARCHAR(30) NOT NULL,
    variavel_sidra VARCHAR(30) NOT NULL,
    classificacao_sidra VARCHAR(160) NOT NULL,
    fonte_id VARCHAR(64) NOT NULL,
    sha256_origem VARCHAR(64) NOT NULL,
    metadados JSONB NOT NULL DEFAULT '{}'::jsonb,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_obs_dpa_var UNIQUE (codigo_ibge, ano_referencia, variavel_codigo, atividade)
);

CREATE INDEX IF NOT EXISTS idx_obs_dpa_mun_ano ON observacoes_dpa_variaveis(codigo_ibge, ano_referencia);
CREATE INDEX IF NOT EXISTS idx_obs_dpa_var ON observacoes_dpa_variaveis(variavel_codigo, ano_referencia);

-- 5. Descritores DPA calculados por município/ano com proveniência completa
CREATE TABLE IF NOT EXISTS descritores_dpa_municipais (
    id BIGSERIAL PRIMARY KEY,
    codigo_ibge VARCHAR(7) NOT NULL REFERENCES municipios(codigo_ibge) ON DELETE RESTRICT,
    ano_referencia INTEGER NOT NULL,
    descritor_id VARCHAR(64) NOT NULL REFERENCES catalogo_descritores_dpa(id) ON DELETE RESTRICT,
    numerador_bruto DOUBLE PRECISION,
    denominador_bruto DOUBLE PRECISION,
    valor_nominal DOUBLE PRECISION,
    valor_real DOUBLE PRECISION,
    base_monetaria VARCHAR(40) NOT NULL DEFAULT 'nominal',
    deflator_fator DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    estado_validade VARCHAR(30) NOT NULL, -- 'calculavel', 'ausente', 'suprimido', 'denominador_zero', 'incompativel', 'inconsistente'
    eh_proxy BOOLEAN NOT NULL DEFAULT FALSE,
    versao VARCHAR(20) NOT NULL DEFAULT '0.1.0',
    hash_calculo VARCHAR(64) NOT NULL,
    calculado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_desc_dpa_mun UNIQUE (codigo_ibge, ano_referencia, descritor_id, base_monetaria)
);

CREATE INDEX IF NOT EXISTS idx_desc_dpa_mun_ano ON descritores_dpa_municipais(codigo_ibge, ano_referencia);
CREATE INDEX IF NOT EXISTS idx_desc_dpa_id ON descritores_dpa_municipais(descritor_id, ano_referencia);

-- 6. Cenários DPA reproduzíveis e congelados (nunca sobrescreve resultados originais)
CREATE TABLE IF NOT EXISTS cenarios_dpa (
    id VARCHAR(64) PRIMARY KEY,
    nome VARCHAR(160) NOT NULL,
    modelo_id VARCHAR(50) NOT NULL,
    ano_referencia INTEGER NOT NULL,
    base_monetaria VARCHAR(40) NOT NULL DEFAULT 'brl_2017_ipca',
    versao_operador VARCHAR(30) NOT NULL DEFAULT 'DPA-OP-001/0.1.0',
    descritores_selecionados JSONB NOT NULL DEFAULT '{}'::jsonb,
    pesos JSONB NOT NULL DEFAULT '{}'::jsonb,
    parametros_k JSONB NOT NULL DEFAULT '{}'::jsonb,
    parametros_modelo JSONB NOT NULL DEFAULT '{}'::jsonb,
    hash_cenario VARCHAR(64) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
