# METIS-REL-PERSP-001 — Relatório de Materialização e Primeiro Experimento (Perspectivas Analíticas)

**Diretriz:** [`METIS-DIR-PERSP-001`](METIS-DIR-PERSP-001.md)  
**Data:** 30 de novembro de 2026  
**Proveniência:** Achados desenvolvidos entre 27 e 29 de novembro de 2026 (BB-CORE, sem acoplamento operacional).

---

## 1. Registro da Materialização (Etapa 6)

### Artefatos Criados e Alterados
- **Diretriz e Documentação:** [`docs/METIS-DIR-PERSP-001.md`](METIS-DIR-PERSP-001.md), [`docs/README.md`](README.md), [`docs/METIS-REL-PERSP-001.md`](METIS-REL-PERSP-001.md).
- **Persistência PostgreSQL:** [`db/migrations/010_perspectivas_analiticas.sql`](../db/migrations/010_perspectivas_analiticas.sql) (eixos temáticos, perspectivas versionadas, relações N:N, questões com avaliação de presença/lacunas, proposições de confronto e registros por dimensão epistêmica).
- **Catálogo e Serviço:** [`data/perspectivas/catalogo_inicial.json`](../data/perspectivas/catalogo_inicial.json), [`scripts/perspectivas_service.py`](../scripts/perspectivas_service.py).
- **Interfaces REST e MCP:** rotas `/api/v1/perspectivas*` em [`scripts/api_server.py`](../scripts/api_server.py) e ferramentas somente leitura `perspectives_catalog` e `perspective_presence` em [`scripts/metis_ops.py`](../scripts/metis_ops.py).
- **Interface Web:** [`web/perspectivas.html`](../web/perspectivas.html) e agrupamento **Laboratório de Investigação Territorial** (Perspectivas Analíticas + Laboratório DPA) na barra lateral de `index.html`, `mapa.html`, `dashboard.html` e `modelos.html`.
- **Testes Automatizados:** [`tests/test_perspectivas.py`](../tests/test_perspectivas.py).

### Verificação de Regressão e Integridade
- `ctest --test-dir build --output-on-failure`: **2/2** aprovados (`nucleo_modelo`, `persistencia_postgis`).
- `python3 -m unittest discover -s tests -p "test_*.py" -v`: **37/37** aprovados (33 testes de regressão existentes + 4 novos testes de Perspectivas Analíticas e paridade REST/MCP).

---

## 2. Primeiro Experimento Cruzado — Caso Pampa / Bagé (`4301602`, 2006 → 2017) (Etapa 4)

### 2.1 O que foi observado no MÉTIS (`Observação`)
Executado via `investigar_cruzado` (`PERSP-RES-SOCIOECO`, questão `Q-PAMPA-INTENSIF`, município `4301602` — Bagé, modelo opcional `EPS-EXP-004`, instrumentos DPA):

| Variável / Instrumento | 2006 | 2017 |
| :--- | :---: | :---: |
| Cobertura vegetal natural ($e$) | `0,7025` | `0,5859` |
| `EPS-EXP-004` ($E$ / $P$ / $S$ / $R$) | `1,20 / 7,16 / 18,01 / 30,26` | `1,09 / 22,40 / 19,48 / 45,48` |
| DPA Trabalho ($V^*/L$) | `41.110,25` | `104.899,34` |
| DPA Tecnológica ($V^*/M$) | `208.315,98` | `381.632,08` |
| DPA Econômica ($V/G$) | `1,75` | `1,45` |
| DPA Econômica Terra ($V^*/A$) | `470,99` | `1.217,70` |
| Episódios investigativos climáticos | `17` registros acumulados | `17` registros acumulados |

### 2.2 O que a nova seção torna explicitamente investigável (`Interpretação`)
1. **Confronto entre referenciais sobre a mesma base empírica:**
   - Sob **Modernização Ecológica**, observa-se expansão expressiva de $V^*/L$, $V^*/M$ e $V^*/A$.
   - Sob **Agroecologia**, a redução da razão produção/despesas ($V/G$: `1,75 → 1,45`) sugere aumento relativo do peso de despesas operacionais/insumos sobre o valor gerado.
   - Sob **Resiliência Socioecológica**, embora $R$ (`EPS-EXP-004`) tenha subido de `30,26` para `45,48` impulsionado por $P$, houve retração simultânea da cobertura vegetal natural (`0,7025 → 0,5859`) em um território com `17` episódios climáticos registrados — materializando a tensão `REL-RES-MOD-01` sem convertê-la em veredito causal.
2. **Distinção explícita de proxies:** $V^*/M$ é sinalizado como proxy por contagem de tratores e $V/G$ como proxy financeira agregada, não representando prova direta de transição agroecológica ou de sustentabilidade ecológica.

### 2.3 Limitações que permanecem e novas capacidades justificadas
- **Lacunas empíricas identificadas:** ausência de qualidade florística do campo nativo, taxa de lotação animal (UA/ha), estoque de carbono no solo, consumo energético e recorte específico de agricultura familiar/agrotóxicos.
- **Capacidades justificadas para etapas futuras (Etapa 5):** integração de uso/cobertura do solo (MapBiomas / campo nativo vs. lavoura), efetivo pecuário por área de pastagem natural e etapa própria de dados educacionais (INEP/Censo Escolar) para a dimensão transversal de Educação.
