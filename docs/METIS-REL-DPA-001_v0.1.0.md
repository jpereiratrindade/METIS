# METIS-REL-DPA-001 v0.1.0 — Relatório Técnico de Implementação Experimental DPA

**Data:** 27/11/2026  
**Diretriz de referência:** `docs/METIS-DIR-DPA-001_v0.1.0.md` e Complementação (27/11/2026)  
**Revisão de referência (base):** `31d194a` (`main`)

---

## 1. Resumo da Arquitetura Implementada
- **Núcleo matemático único em C++26 (`include/resiliencia/model.hpp`, `src/model.cpp`, `src/main.cpp`):**
  - Preservados integralmente os quatro modelos originais (`EPS-REF-001`, `EPS-EXP-002`, `EPS-EXP-003`, `EPS-EXP-004`) e `pontuar()` / `confrontar_modelos()`.
  - Implementado o operador experimental DPA (`combinar_produtividade_dpa`, `pontuar_dpa`, `confrontar_modelos_dpa`) com `z_i = D_i / (D_i + k_i)`, pesos inicialmente zerados (`delta_r = 0` exato), validação estrita de domínio/finitude e bloqueio de renormalização silenciosa quando um descritor ativo é ausente/suprimido/inválido.
  - Adicionado subcomando `resiliencia-rs dpa-eval` para consumo direto por Python/REST/MCP sem duplicação das equações matemáticas.
- **Banco PostgreSQL + PostGIS (`db/migrations/009_dpa_e_regionalizacao.sql`):**
  - Estrutura genérica e versionada de regionalizações (`regionalizacoes`, `regioes`, `regiao_municipios`) populada com Regiões Geográficas Imediatas (43), Regiões Geográficas Intermediárias (8), Microrregiões (35) e Mesorregiões (7) via IBGE Localidades API v1.
  - Catálogo extensível (`catalogo_descritores_dpa`), deflatores parametrizados (`deflatores_economicos`, IPCA Dez/2006 → Dez/2017 = `1.880063478709776` via SIDRA tabela 1737 var 2266), observações brutas (`observacoes_dpa_variaveis`), descritores materializados (`descritores_dpa_municipais`) e cenários congelados (`cenarios_dpa`).
- **ETL SIDRA 2006 e 2017 (`scripts/carregar_dados_dpa.py`):**
  - Trabalho (`L`): T6887 var 185 (2017) e T956 var 2379 (2006).
  - Tecnologia proxy (`M`, tratores): T6869 var 1862 (2017) e T3641 var 1862 (2006), explicitamente marcada como `eh_proxy = TRUE` (`K_s` indisponível no Censo).
  - Econômica (`G`, despesas): T6899 var 1996 (2017) e T833 var 1996 (2006).
  - Física (`Q_i/A_i` e `Q_i/B_i`): lavouras temporárias T6957 (2017) e T822 (2006) para soja, milho, arroz, trigo, feijão preto, fumo e mandioca; leite de vaca T6912 (2017) e T1673 (2006).
- **Serviço compartilhado, REST, MCP e Web (`scripts/dpa_service.py`, `scripts/api_server.py`, `scripts/metis_ops.py`, `web/dpa.js`):**
  - API REST: `/api/v1/dpa/catalogo`, `/api/v1/dpa/municipios`, `/api/v1/dpa/regionais`, `/api/v1/dpa/municipios/<ibge>/dossie`.
  - MCP (leitura): `dpa_catalog`, `dpa_evaluate`, `dpa_regional`.
  - Interface Web: `web/dpa.js` integrado a `web/mapa.html` e `web/dashboard.html`, preservando os seletores e identidade visual existentes, com suporte a regionalizações (Modos A e B), trajetória 2006/2017, confrontação 4 modelos, restauração de referência (`pesos = 0`) e exportação JSON.

---

## 2. Cobertura e Resultados Experimentais (497 municípios)
Arquivo de referência gerado: `results/DPA_EXPERIMENTO_RESUMO.json` (e `data/gerados/dpa_cobertura_2006_2017.json`).
- **2017 (soja + trabalho + trator proxy, pesos 0.1/0.1/0.1, `EPS-EXP-004`):** 402 `experimental_dpa`, 90 `dpa_indisponivel` (sem soja/sigilo), 5 incompletos na base EPS.
- **2006 (mesma configuração, `brl_2017_ipca`):** 369 `experimental_dpa`, 124 `dpa_indisponivel`, 4 incompletos na base EPS.
- **Bagé (`4301602`, 2017):** `R = 45.478122`, `P = 22.403172`, `P* = 23.739508`, `R* = 46.929281`, `ΔR = +1.451159`.
- **Região Imediata de Bagé (7 municípios, Modo B — totais primários):** cobertura `7/7`, `V*/L = 90.195,16 R$/pessoa`, `V*/M = 348.071,93 R$/trator`, `Soja = 2,93 t/ha`, `V/G = 1,625`, `R_reg = 48.640773`, `R*_reg = 49.471472`, `ΔR_reg = +0.830699`.

---

## 3. Limitações e Notas Metodológicas
- `2006:fis_leite_l_vaca` (tabela SIDRA 1673 com filtro `12517[113601]`) retornou série vazia na consulta automática (`ausente: 497`); não foi fabricada cobertura.
- `EPS-REF-001` utiliza percentis municipais `q10`/`q90`; conforme Seção 5 de `METIS-DIR-DPA-001`, o Modo B regional retorna `nao_definido_para_escala_regional` para `EPS-REF-001`.
- Diferenças `ΔR` são contrafactuais matemáticos exploratórios e **não** representam validação empírica nem impacto causal sobre resiliência real.

---

## 4. Verificação Automatizada
- `ctest --test-dir build --output-on-failure`: **2/2** (`nucleo_modelo`, `persistencia_postgis`).
- `python3 -m unittest discover -s tests -p "test_*.py" -v`: **33/33** (inclui `tests/test_dpa.py` com equivalência exata dos 28 resultados de `fixtures/METIS-EXP-DPA-001_v0.1.0.csv`, identidade de pesos nulos, agregação regional Modos A/B e paridade MCP/REST).
