-- ==============================================================================
-- MÉTIS — Migração 010: Perspectivas Analíticas (METIS-DIR-PERSP-001)
-- ==============================================================================
-- Incorporação experimental e aditiva de Perspectivas Analíticas como objetos
-- científicos autônomos, preservando integralmente modelos EPS, DPA, episódios
-- investigativos e registros históricos canônicos.
-- ==============================================================================

-- 1. Eixos Temáticos (espaços abertos de investigação, sem conversão em escores EPS)
CREATE TABLE IF NOT EXISTS eixos_tematicos (
    id VARCHAR(40) PRIMARY KEY,
    ordem INTEGER NOT NULL UNIQUE,
    nome VARCHAR(160) NOT NULL,
    espaco_analise TEXT NOT NULL,
    possibilidades_projecao TEXT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO eixos_tematicos (id, ordem, nome, espaco_analise, possibilidades_projecao) VALUES
('EIXO-01', 1, 'Desenvolvimento econômico e conservação', 'Relações entre atividade econômica, biodiversidade e integridade ecológica', 'Desenvolvimento associado à conservação'),
('EIXO-02', 2, 'Modernização dos sistemas produtivos', 'Eficiência, dependência de insumos, tecnologia e diversificação', 'Transição dos sistemas agropecuários'),
('EIXO-03', 3, 'Transição energética e descarbonização', 'Matriz energética, emissões e estoque de carbono', 'Trajetórias de baixo carbono'),
('EIXO-04', 4, 'Valorização dos recursos naturais', 'Capital natural, serviços ecossistêmicos e patrimônio biológico', 'Novas possibilidades econômicas territoriais'),
('EIXO-05', 5, 'Relações sociedade–natureza', 'Organização social, cultura, instituições e apropriação dos recursos', 'Transformações socioecológicas'),
('EIXO-06', 6, 'Desenvolvimento rural sustentável', 'Demografia, renda, infraestrutura, educação e permanência no campo', 'Vitalidade e continuidade territorial')
ON CONFLICT (id) DO NOTHING;

-- 2. Perspectivas Analíticas como objetos científicos versionados
CREATE TABLE IF NOT EXISTS perspectivas_analiticas (
    id VARCHAR(80) PRIMARY KEY,
    versao VARCHAR(30) NOT NULL DEFAULT '0.1.0',
    nome VARCHAR(180) NOT NULL,
    subtitulo VARCHAR(260),
    identidade_conceitual TEXT NOT NULL,
    referencias_bibliograficas JSONB NOT NULL DEFAULT '[]'::jsonb,
    variaveis_observaveis JSONB NOT NULL DEFAULT '[]'::jsonb,
    hipoteses_mecanismos JSONB NOT NULL DEFAULT '[]'::jsonb,
    escalas JSONB NOT NULL DEFAULT '{}'::jsonb,
    metodos_investigativos JSONB NOT NULL DEFAULT '[]'::jsonb,
    possibilidades_projecao JSONB NOT NULL DEFAULT '[]'::jsonb,
    limitacoes_incertezas JSONB NOT NULL DEFAULT '[]'::jsonb,
    dimensao_educacao JSONB NOT NULL DEFAULT '{}'::jsonb,
    proveniencia_bb_core JSONB NOT NULL DEFAULT '{}'::jsonb,
    adesao_institucional BOOLEAN NOT NULL DEFAULT FALSE,
    assinatura_sha256 VARCHAR(64) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Relação muitos-para-muitos entre Perspectivas e Eixos Temáticos
CREATE TABLE IF NOT EXISTS perspectivas_eixos (
    perspectiva_id VARCHAR(80) NOT NULL REFERENCES perspectivas_analiticas(id) ON DELETE CASCADE,
    eixo_id VARCHAR(40) NOT NULL REFERENCES eixos_tematicos(id) ON DELETE CASCADE,
    enfoque TEXT,
    PRIMARY KEY (perspectiva_id, eixo_id)
);

-- 4. Questões de Investigação e Avaliação da Presença no MÉTIS
CREATE TABLE IF NOT EXISTS questoes_investigacao (
    id VARCHAR(80) PRIMARY KEY,
    perspectiva_id VARCHAR(80) NOT NULL REFERENCES perspectivas_analiticas(id) ON DELETE CASCADE,
    titulo VARCHAR(220) NOT NULL,
    pergunta TEXT NOT NULL,
    escala_pertinente VARCHAR(120) NOT NULL,
    observacao_requerida JSONB NOT NULL DEFAULT '[]'::jsonb,
    interpretacao_guia TEXT NOT NULL,
    projecao_possivel TEXT NOT NULL,
    avaliacao_presenca_metis JSONB NOT NULL DEFAULT '{}'::jsonb,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS questoes_eixos (
    questao_id VARCHAR(80) NOT NULL REFERENCES questoes_investigacao(id) ON DELETE CASCADE,
    eixo_id VARCHAR(40) NOT NULL REFERENCES eixos_tematicos(id) ON DELETE CASCADE,
    PRIMARY KEY (questao_id, eixo_id)
);

-- 5. Confronto entre Perspectivas (proposições fundamentadas, revisáveis e contestáveis)
CREATE TABLE IF NOT EXISTS relacoes_perspectivas (
    id VARCHAR(80) PRIMARY KEY,
    perspectiva_origem_id VARCHAR(80) NOT NULL REFERENCES perspectivas_analiticas(id) ON DELETE CASCADE,
    perspectiva_destino_id VARCHAR(80) NOT NULL REFERENCES perspectivas_analiticas(id) ON DELETE CASCADE,
    tipo_relacao VARCHAR(30) NOT NULL
        CHECK (tipo_relacao IN ('sinergia', 'tensao', 'contradicao', 'complementaridade')),
    contexto_territorial TEXT NOT NULL,
    proposicao TEXT NOT NULL,
    fundamentacao TEXT NOT NULL,
    atribuicao TEXT NOT NULL,
    revisavel BOOLEAN NOT NULL DEFAULT TRUE,
    contestavel BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (perspectiva_origem_id <> perspectiva_destino_id)
);

-- 6. Registros investigativos associados a perspectivas (separando Observação/Interpretação/Projeção)
CREATE TABLE IF NOT EXISTS registros_perspectiva_territorio (
    id VARCHAR(80) PRIMARY KEY,
    request_id UUID NOT NULL UNIQUE,
    assinatura_sha256 VARCHAR(64) NOT NULL,
    perspectiva_id VARCHAR(80) NOT NULL REFERENCES perspectivas_analiticas(id) ON DELETE RESTRICT,
    questao_id VARCHAR(80) REFERENCES questoes_investigacao(id) ON DELETE RESTRICT,
    codigo_ibge VARCHAR(7) REFERENCES municipios(codigo_ibge) ON DELETE RESTRICT,
    dimensao_epistemica VARCHAR(30) NOT NULL
        CHECK (dimensao_epistemica IN ('observacao', 'interpretacao', 'projecao')),
    conteudo TEXT NOT NULL,
    limitacoes TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status IN ('pendente_revisao', 'registrado', 'contestado', 'descartado')),
    origem_tipo VARCHAR(30) NOT NULL DEFAULT 'mcp_client',
    origem_cliente VARCHAR(120) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_questoes_perspectiva ON questoes_investigacao(perspectiva_id);
CREATE INDEX IF NOT EXISTS idx_relacoes_origem ON relacoes_perspectivas(perspectiva_origem_id);
CREATE INDEX IF NOT EXISTS idx_relacoes_destino ON relacoes_perspectivas(perspectiva_destino_id);
CREATE INDEX IF NOT EXISTS idx_reg_persp_ibge ON registros_perspectiva_territorio(codigo_ibge);
CREATE INDEX IF NOT EXISTS idx_reg_persp_dim ON registros_perspectiva_territorio(dimensao_epistemica);
