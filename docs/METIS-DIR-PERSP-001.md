# METIS-DIR-PERSP-001 — Diretriz Científica e Arquitetural para Incorporação Experimental de Perspectivas Analíticas

**Código:** `METIS-DIR-PERSP-001`  
**Versão:** `0.1.0` (Experimental)  
**Data:** 30 de novembro de 2026  
**Referência de Proveniência:** Achados desenvolvidos entre 27 e 29 de novembro de 2026 (vinculação intelectual ao registro original no BB-CORE, sem acoplamento operacional).

---

## 1. Finalidade e Princípio de Preservação

Esta diretriz formaliza a incorporação experimental da seção **Perspectivas Analíticas** ao **MÉTIS** (*Laboratório Científico Aberto de Resiliência Agroterritorial*), por **extensão aditiva** das capacidades existentes.

### 1.1 Preservação Integral
Permanecem integralmente preservados, sem remoção, substituição ou reinterpretação compulsória:
- O núcleo computacional **C++26** (`src/model.cpp`, `include/resiliencia/model.hpp`, `build/resiliencia-rs`).
- O modelo de referência `EPS-REF-001` e os modelos experimentais `EPS-EXP-002`, `EPS-EXP-003` e `EPS-EXP-004`, bem como as formulações de $R$, $E$, $P$ e $S$.
- Os descritores de produtividade agropecuária (**DPA**) e o operador experimental $R^*$ (`METIS-DIR-DPA-001`).
- A Bancada Triaxial, o Confronto Intramunicipal, a análise de trajetórias decenais (2006–2017) e o Motor de Episódios Investigativos (`METIS-DIR-EVID-001`).
- As integrações externas (IBGE/SIDRA, INMET, AdaptaBrasil MCTI, SIMAGRO-RS), os contratos públicos REST e MCP vigentes, os 4 ambientes Web existentes (`index.html`, `mapa.html`, `dashboard.html`, `modelos.html`) e todos os registros históricos imutáveis.

---

## 2. Inventário do Estado Basal (Pré-Incorporação — Etapa 1)

Registrado em `2026-11-30` antes de qualquer alteração funcional ou estrutural:

- **Repositório Git:** branch `main`, commit `cd54c40` (`fix(web): alterna para camada R* ao ativar qualquer peso DPA`), versão `0.3.0`.
- **Núcleo C++26:** `build/resiliencia-rs` operacional com modos `compute` e `dpa-eval` sobre os 497 municípios do RS.
- **Persistência PostgreSQL 17 + PostGIS 3.5:** migrações `001` a `009` aplicadas; 497 municípios homologados, séries censitárias 2006 e 2017, malha 2022, catálogo AdaptaBrasil, avisos INMET com histórico temporal, alertas SIMAGRO, descritores DPA e `propostas_investigacao_mcp`.
- **Testes de Referência Executados (100% aprovados):**
  - `ctest --test-dir build --output-on-failure`: **2/2** aprovados (`nucleo_modelo`, `persistencia_postgis`).
  - `python3 -m unittest discover -s tests -p "test_*.py" -v`: **33/33** aprovados (`test_dpa.py`, `test_inmet_temporal.py`, `test_mcp.py`, `test_persistencia.py`, `test_simagro.py`).
- **Pontos de Integração Identificados:**
  - *Persistência:* nova migração `db/migrations/010_perspectivas_analiticas.sql`.
  - *Domínio & MCP:* `scripts/metis_ops.py` e `scripts/metis_mcp.py` (novas ferramentas `readOnlyHint: true` e extensão controlada de propostas candidatas).
  - *API REST:* `scripts/api_server.py` (rotas `/api/v1/perspectivas/*`).
  - *Interface Web:* nova página independente `web/perspectivas.html` integrada à barra lateral de navegação, consumindo a API sem duplicar cálculos.

---

## 3. Separação Epistêmica Obrigatória

Toda estrutura de dados, resposta de API/MCP e visualização na seção **Perspectivas Analíticas** deve distinguir explicitamente três dimensões:

1. **Observação (*o que existe?*):** dados empíricos brutos, indicadores calculados, séries históricas e eventos registrados (IBGE, DPA, AdaptaBrasil, INMET, SIMAGRO).
2. **Interpretação (*o que está acontecendo?*):** processos, relações, contradições, hipóteses explicativas e mecanismos propostos por um referencial teórico específico.
3. **Projeção (*o que poderia acontecer?*):** cenários alternativos, intervenções, transições e possíveis consequências — diferenciando explicitamente *sensibilidade paramétrica*, *simulação de cenários*, *projeção de trajetórias* e *investigação causal*.

Nenhum resultado interpretativo ou prospectivo pode ser apresentado como fato empírico validado sem a correspondente fundamentação e declaração de incertezas.

---

## 4. Estrutura Formal dos Objetos Científicos

### 4.1 Perspectiva Analítica (`perspectiva`)
Objeto científico autônomo, versionado, extensível e revisável. A incorporação de um referencial não representa adesão institucional nem reconhecimento automático de validade.

| Campo | Descrição |
| :--- | :--- |
| `id` / `versao` | Identificador único estável (ex.: `PERSP-RES-SOCIOECO`) e versão semântica. |
| `identidade_conceitual` | Nome, síntese da formulação conceitual e escopo epistemológico. |
| `referencias_bibliograficas` | Lista estruturada de obras, autores e marcos teóricos de referência. |
| `eixos_tematicos` | Vínculo N:N com os 6 eixos temáticos abertos. |
| `questoes_investigacao` | Conjunto de perguntas investigativas associadas ao referencial. |
| `variaveis_observaveis` | Variáveis e processos requeridos pelo referencial (presentes ou ausentes no MÉTIS). |
| `hipoteses_mecanismos` | Hipóteses e mecanismos explicativos declarados. |
| `escalas` | Escalas espaciais (municipal, regional, bioma, bacia) e temporais pertinentes. |
| `metodos_investigativos` | Métodos quantitativos, qualitativos ou mistos associados. |
| `possibilidades_projecao` | Tipos de cenários ou transições investigáveis (e pré-requisitos metodológicos). |
| `limitacoes_incertezas` | Pontos cegos, premissas fortes e limites conhecidos do próprio referencial. |

Catálogo inicial aberto (não exaustivo): *Modernização Ecológica*, *Agroecologia*, *Economia Ecológica*, *Intensificação Sustentável* e *Resiliência Socioecológica*.

### 4.2 Eixos Temáticos (Espaços Abertos de Investigação)
Os seis eixos constituem espaços temáticos com relação **muitos-para-muitos (N:N)** com perspectivas e questões, **sem** conversão em novas dimensões matemáticas obrigatórias do modelo EPS:
1. Desenvolvimento econômico e conservação.
2. Modernização dos sistemas produtivos.
3. Transição energética e descarbonização.
4. Valorização dos recursos naturais.
5. Relações sociedade–natureza.
6. Desenvolvimento rural sustentável.

A arquitetura prevê ainda a **Educação como dimensão transversal** (acesso, trajetórias, aprendizagem, formação profissional, infraestrutura, inclusão, modalidades, financiamento e distribuição territorial), sem alteração imediata da dimensão $S$ nos modelos EPS.

### 4.3 Avaliação da Presença no MÉTIS (Diagnóstico de Cobertura Epistêmica)
Funcionalidade central da seção: para cada perspectiva e questão investigativa, avaliar sem gerar índices ou rankings agregados:
- **Disponibilidade de dados:** o que já existe no MÉTIS (IBGE 2006/2017, DPA, AdaptaBrasil, INMET, SIMAGRO).
- **Pertinência conceitual:** se a variável disponível mede diretamente o fenômeno ou atua apenas como proxy indireta.
- **Adequação metodológica:** quais modelos (`EPS-*`, `DPA`) e métodos existentes são aplicáveis.
- **Suficiência de evidências:** quais hipóteses podem ser examinadas hoje, quais permanecem sem condições de investigação e quais lacunas empíricas ou metodológicas precisam ser preenchidas.

### 4.4 Confronto entre Perspectivas (`relacoes_perspectivas`)
Relações de `sinergia`, `tensao`, `contradicao` ou `complementaridade` entre perspectivas sobre um mesmo fenômeno territorial são registradas como proposições **fundamentadas, contextualizadas, atribuíveis, revisáveis e contestáveis**, sem presumir relações universais nem hierarquia de superioridade.

---

## 5. Continuidade Intelectual (BB-CORE) e Segurança

- **Rastreabilidade sem acoplamento:** o vínculo com o achado original no BB-CORE é mantido por metadados de proveniência (`referencia_achado`, formulação original, contexto de emergência, decisões e evidências de materialização), sem dependência operacional do BB-CORE, BB-KERNEL ou sistema BB.
- **Segurança e integridade:** validação estrita de entradas, imutabilidade/versionamento de registros canônicos, escrita restrita via propostas candidatas opt-in (`METIS_MCP_ALLOW_WRITES=1`), limites de execução, testes automatizados de regressão e preservação da vedação a rankings competitivos entre municípios (`METIS-DIR-LEG-001`).

---

## 6. Critérios de Aceitação da Primeira Entrega Funcional (Etapa 3)

1. Todas as funcionalidades anteriores permanecem operacionais e os testes de regressão existentes passam integralmente.
2. A seção **Perspectivas Analíticas** é acessível de forma independente na navegação Web (`web/perspectivas.html`).
3. Pelo menos uma perspectiva encontra-se formalmente representada e persistida.
4. É possível consultar sua fundamentação, suas questões investigativas e a relação explícita com os recursos existentes no MÉTIS.
5. As lacunas empíricas, conceituais e metodológicas são explicitamente identificadas.
6. A incorporação está documentada e vinculada ao achado original.
7. Nenhum resultado científico é apresentado como validado sem fundamentação correspondente.
