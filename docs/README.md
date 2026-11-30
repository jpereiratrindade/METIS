# MÉTIS — Acervo Documental e Arquitetura do Conhecimento

Bem-vindo ao índice central da documentação científica, arquitetural e normativa do **MÉTIS** (Laboratório Científico Aberto de Resiliência Agroterritorial), componente do **Ecossistema SisTer**.

---

## 🗺️ Mapa de Documentos

```
docs/
├── README.md                               # Este índice geral do acervo
├── METIS-DIR-EVID-001.md                   # [METIS-DIR-EVID-001] Diretriz de evidências climáticas (AdaptaBrasil/INMET) e episódios investigativos
├── METIS-DIR-INMET-002.md                  # [METIS-DIR-INMET-002] Histórico temporal, auditoria e sincronização INMET
├── HOMOLOGACAO-PERSISTENCIA-001.md         # [METIS-REL-PERSIST-001 - v2.0.0] Homologação integral da persistência (Migrações 001 a 006)
├── GOVERNANCA-DADOS-E-MARCO-LEGAL.md       # [METIS-DIR-LEG-001 - v1.0.0] Conformidade LGPD, LAI, Dados Abertos e Disclaimer
├── USABILIDADE-ACESSIBILIDADE-E-BOAS-PRATICAS.md # [METIS-DIR-USA-001 - v1.2.0] Nielsen, Shneiderman, WCAG 2.1 AA e laudo pericial
├── METIS-OPEN-001_v0.1.0.md                # [METIS-OPEN-001] Diretriz de abertura pública universal, API e dashboard
├── METIS-DIR-MULTI-002.md                  # [METIS-DIR-MULTI-002] Laboratório multimodelo, multitemporal e bancada triaxial
├── METIS-DIR-MUN-001.md                    # [METIS-DIR-MUN-001] Reorientação metodológica: invariância municipal e escala k
├── EXPLORACAO-TERRITORIAL_v0.1.1.md        # [METIS-SPEC-EXP-002 - v0.3.0] Especificação técnica cartográfica, multicamada e 7 áreas
├── RESILIENCIA-SISTEMA-EXP-001_v0.1.0.md   # Prova conceitual de referência inicial (EPS-REF-001)
├── METIS-ESP-MOD-001_v0.3.2.tex            # Especificação matemática principal dos modelos EPS
├── METIS-ESP-DPA-001_v0.1.0.tex            # Fundamentação científica dos descritores de produtividade (DPA)
├── METIS-DIR-DPA-001_v0.1.0.md             # Instrução operacional para incorporação experimental DPA
├── METIS-REL-DPA-001_v0.1.0.md             # Relatório técnico de implementação, cobertura e verificação DPA
└── METIS-DIR-PERSP-001.md                  # [METIS-DIR-PERSP-001] Incorporação experimental de Perspectivas Analíticas
└── METIS-REL-PERSP-001.md                  # [METIS-REL-PERSP-001] Relatório de materialização e primeiro experimento (Pampa/Bagé)
```

---

## 📋 Síntese dos Documentos Normativos e Técnicos

### 1. Governança, Legislação e Ética
- **[GOVERNANCA-DADOS-E-MARCO-LEGAL.md](GOVERNANCA-DADOS-E-MARCO-LEGAL.md) (`METIS-DIR-LEG-001` - v1.0.0):**  
  Analisa e fundamenta a conformidade jurídica com a **LGPD (Lei 13.709/2018)** (não tratamento de dados pessoais em bases estatísticas municipais e privacidade por design), a **LAI (Lei 12.527/2011)** e o **Decreto de Dados Abertos (Decreto 8.777/2016)**, a licença livre **GNU GPL v3.0**, a atribuição às bases do **IBGE (Censo Agropecuário 2017)** e o **Termo de Responsabilidade Científica (Disclaimer)** com vedação a ranqueamentos competitivos.

### 2. Usabilidade, Acessibilidade e Engenharia
- **[HOMOLOGACAO-PERSISTENCIA-001.md](HOMOLOGACAO-PERSISTENCIA-001.md) (`METIS-REL-PERSIST-001` - v2.0.0):**  
  Homologação formal das **Migrações 001 a 006**: banco PostgreSQL 17 + PostGIS 3.5, 497 municípios, séries censitárias 2006/2017, imutabilidade científica, catálogo AdaptaBrasil MCTI, cruzamento espacial de avisos INMET, motor de episódios investigativos, auditoria temporal append-only, advisory locks e 14 critérios de teste automatizados.
- **[USABILIDADE-ACESSIBILIDADE-E-BOAS-PRATICAS.md](USABILIDADE-ACESSIBILIDADE-E-BOAS-PRATICAS.md) (`METIS-DIR-USA-001` - v1.2.0):**  
  Avaliação formal segundo as **10 Heurísticas de Usabilidade de Nielsen**, aplicação do **Mantra da Exploração Visual de Shneiderman**, requisitos de **Acessibilidade Web (WCAG 2.1 AA / e-MAG brasileiro)**, incorporação do laudo técnico de inspeção pericial e diretrizes de navegação por teclado e busca não-intrusiva.

### 3. Evidências Empíricas e Vigilância Operacional
- **[METIS-DIR-EVID-001.md](METIS-DIR-EVID-001.md) (`METIS-DIR-EVID-001` - v0.1.0):**  
  Diretriz de integração contínua do **AdaptaBrasil (MCTI)** (558 indicadores, projeções IPCC 2030/2050) e do **INMET** (avisos meteorológicos operacionais em tempo real e cruzamento PostGIS via `ST_Intersects`). Define o **Motor de Episódios Investigativos** que congela o estado basal $R(t_0)$ perante eventos severos e estabelece o isolamento epistêmico entre a equação matemática territorial e a confrontação empírica externa.
- **[METIS-DIR-INMET-002.md](METIS-DIR-INMET-002.md) (`METIS-DIR-INMET-002` - v1.0.0):**  
  Diretriz de sincronização, versionamento append-only e auditoria temporal contínua das evidências meteorológicas do INMET com integridade criptográfica SHA-256 e exclusão mútua distribuída via advisory lock PostgreSQL.

### 4. Abertura Científica e Distribuição Pública
- **[METIS-OPEN-001_v0.1.0.md](METIS-OPEN-001_v0.1.0.md) (`METIS-OPEN-001` - v0.1.0):**  
  Diretriz arquitetural para acesso público universal sem autenticação, isolamento de credenciais, estruturação do feed de achados científicos categorizados, resumos didáticos para totens digitais e contratos da API REST somente-leitura.

### 5. Metodologia Multimodelo e Triaxial
- **[METIS-DIR-MULTI-002.md](METIS-DIR-MULTI-002.md) (`METIS-DIR-MULTI-002` - v0.3.0):**  
  Especifica a evolução para a Bancada Epistêmica Triaxial (Modelo, Ano de Referência, Trajetória) e define os quatro modelos do catálogo: `EPS-REF-001` (Referência histórica), `EPS-EXP-002` (Aditivo linear), `EPS-EXP-003` (Sinergia não-linear) e `EPS-EXP-004` (Autônomo municipal).
- **[METIS-DIR-MUN-001.md](METIS-DIR-MUN-001.md) (`METIS-DIR-MUN-001` - v0.1.0):**  
  Documenta a decisão de reorientação para adotar o município como unidade individual e autônoma de investigação, eliminando a dependência intermunicipal por quantis e introduzindo a escala $k$.

### 6. Especificação Funcional e Histórico Conceitual
- **[EXPLORACAO-TERRITORIAL_v0.1.1.md](EXPLORACAO-TERRITORIAL_v0.1.1.md) (`METIS-SPEC-EXP-002` - v0.3.0):**  
  Detalhamento da interface em dois níveis: visão cartográfica dinâmica com 7 camadas temáticas (incluindo Alertas INMET com seleção e isolamento individual de avisos, e Risco AdaptaBrasil) e ambiente analítico municipal estruturado em 7 áreas especializadas (Resultados, Trajetória Decenal, Evidências Climáticas, Confronto Multimodelo, Insumos Censitários, Parâmetros Experimentais e Hipótese Relacional).
- **[RESILIENCIA-SISTEMA-EXP-001_v0.1.0.md](RESILIENCIA-SISTEMA-EXP-001_v0.1.0.md) (`RESILIENCIA-SISTEMA-EXP-001` - v0.1.0):**  
  Registro histórico da primeira prova de cálculo executável e da formulação original $R = E(P+S)$.

### 7. Descritores de Produtividade (DPA) e Regionalizações Versionadas
- **[METIS-DIR-DPA-001_v0.1.0.md](METIS-DIR-DPA-001_v0.1.0.md) (`METIS-DIR-DPA-001` - v0.1.0):**  
  Instrução operacional para ampliar o MÉTIS (sem substituir os 4 modelos EPS) com quatro famílias de descritores de produtividade (trabalho, tecnológica, econômica e física), operador experimental convexo $P^*_j$, regionalizações versionadas (Modos A e B) e paridade entre interface, REST, MCP e núcleo C++26.
- **[METIS-REL-DPA-001_v0.1.0.md](METIS-REL-DPA-001_v0.1.0.md) (`METIS-REL-DPA-001` - v0.1.0):**  
  Relatório técnico da implementação: migração `009`, ETL SIDRA 2006/2017 com deflator IPCA (`1,880063`), cobertura dos 497 municípios e validação cruzada C++26 × fixture Python (`METIS-EXP-DPA-001_v0.1.0`).
- **[METIS-ESP-MOD-001_v0.3.2.tex](METIS-ESP-MOD-001_v0.3.2.tex)** e **[METIS-ESP-DPA-001_v0.1.0.tex](METIS-ESP-DPA-001_v0.1.0.tex):**  
  Especificações matemáticas de referência em LaTeX.

---

## 🔬 Princípio Orientador Permanente

> **"Sempre pronto. Sempre incompleto!"**  
> Toda a documentação e código do MÉTIS são versionados com rigor no Git para permitir que a comunidade científica audite, critique e aprimore as hipóteses de modelagem territorial.
