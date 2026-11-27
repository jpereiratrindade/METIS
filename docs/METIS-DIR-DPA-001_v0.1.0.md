# MÉTIS — Incorporação experimental dos descritores de produtividade

| Metadado | Identificação |
|---|---|
| Documento | METIS-DIR-DPA-001 |
| Versão | 0.1.0 |
| Data | 27/11/2026 |
| Natureza | Instrução operacional proposta à equipe |
| Estado | Proposta para implementação experimental |
| Antecedentes | METIS-ESP-MOD-001 v0.3.2; METIS-ESP-DPA-001 v0.1.0; METIS-EXP-DPA-001 v0.1.0 |
| Abrangência | Municípios do RS, recortes regionais existentes e períodos disponíveis |
| Arquitetura | Núcleo C++26, banco e interface web existentes, API REST e MCP |

## 1. Objetivo e princípio de implementação

Ampliar as funcionalidades já existentes do MÉTIS para que os descritores de produtividade sejam objetos de investigação, visualização espacial, análise regional e temporal, experimentação matemática e interpretação dos modelos EPS. Não criar uma aplicação ou laboratório paralelo. Reutilizar os fluxos, componentes, geometrias, seletores e padrões visuais existentes, após inventário do repositório. Não alterar os quatro modelos originais, nem seus resultados históricos, suas escalas ou seus parâmetros padrão.

O resultado deve permitir investigar os descritores independentemente de R e, opcionalmente, incorporar suas contribuições em variantes experimentais dos modelos vigentes. A implementação é exploratória, sem validação empírica da resiliência.

## 2. Inventário e aquisição dos dados

Antes de modificar o código, identificar a revisão do repositório, as rotinas EPS, o esquema do banco, ETL, as delimitações regionais, as funcionalidades de visualização e os contratos REST/MCP vigentes. Registrar a linha de base e os testes de regressão. Inventariar as variáveis efetivamente disponíveis para 2006 e 2017 e consultar os metadados originais dos agregados IBGE/SIDRA para preencher lacunas. Não pressupor cobertura ou equivalência entre censos.

| Família | Indicador inicial | Dados necessários | Condições |
|---|---|---|---|
| Trabalho | V*/L | Valor real da produção e pessoas ocupadas | Proxy quando L for contagem de pessoas, não horas de trabalho |
| Tecnologia | V*/K_s | Valor real da produção e serviços de capital | Se indisponível, não imputar; V*/M (por trator) somente como proxy separada, explicitamente selecionável |
| Econômica | V*/A; V/G | Valor da produção, área e despesas compatíveis | V/A nominal já integra P; V/G é razão adicional, não lucro |
| Física | Q_i/A_i ou Q_i/B_i | Quantidade e área ou efetivo pertinente à atividade i | Unidade e atividade explícitas; não somar produtos heterogêneos |

V* indica valor em base monetária comum, V valor nominal, L pessoas ocupadas, K_s serviços de capital, M tratores, G despesas, A área de referência, Q_i quantidade, A_i área e B_i efetivo associado à produção i. Indicadores de adoção tecnológica (por exemplo, tratores/ha) são indicadores de estrutura, não medidas de produtividade. Nenhuma substituição de medida por proxy deve ocorrer automaticamente.

Conservar numerador e denominador brutos, unidade, atividade, fonte/tabela/classificação, recorte, período, deflator, método, versão, hash e data de cálculo. Estados distintos: calculável, ausente, suprimido, denominador zero, incompatível, inconsistente. Não transformar ausências ou sigilo em zero. Zero observado válido pode gerar produtividade nula. Conservar os dados nominais e a implementação EPS histórica.

## 3. Extensão matemática opcional dos quatro modelos

Para cada município, ano e modelo j, conservar E_j, P_j, S_j e a função de agregação F_j. Acrescentar uma variante experimental identificada pelo modelo-base e pela versão do operador DPA, sem editar as fórmulas originais:

```
z_i = D_i / (D_i + k_i)
P*_j = (1 - sum(a_i)) P_j + s_j sum(a_i z_i)
R*_j = F_j(E_j, P*_j, S_j; theta_j)
Delta_R_j = R*_j - R_j
```

D_i >= 0 e finito; k_i > 0 e na mesma unidade de D_i; a_i >= 0; soma dos pesos <= 1. s_j = 100 para EXP-002 e 50 para REF-001, EXP-003 e EXP-004. theta_j contém os parâmetros já existentes do modelo. Não recalibrar percentis do REF-001 por efeito do DPA. Para pesos nulos, recuperar exatamente a saída do modelo-base, mesmo sem dados DPA. Com peso positivo e descritor inválido, não calcular a variante nem renormalizar os pesos silenciosamente. Validar também finitude dos parâmetros e as condições de domínio. Não aplicar a transformação a valores negativos sem especificação própria.

| Modelo | Agregação a preservar na variante |
|---|---|
| EPS-REF-001 | E(P*+S) |
| EPS-EXP-002 | w_e E + w_p P* + w_s S, na escala própria do modelo |
| EPS-EXP-003 | E(P*+S) + lambda P*S/50 |
| EPS-EXP-004 | E(P*+S) |

As escalas e a construção de E e S são próprias de cada modelo. A seleção inicial de novos descritores para o operador compreende trabalho, tecnologia e física; V/G pode ser ativado separadamente como quarta entrada. Não incluir novamente V/A como novo fator sem explicitar a hipótese de dupla representação. Os pesos de 10% usados no teste sintético não são valores homologados; iniciar a extensão desativada (pesos zero). Os k_i precisam ser escolhidos explicitamente, com unidade, justificativa e versão; não derivá-los automaticamente de rankings ou percentis territoriais.

Para o efeito isolado de i, ativar apenas a_i, com os demais pesos zero, e subtrair R original. Para o efeito combinado, ativar o conjunto escolhido e subtrair R original. A aditividade dos efeitos é esperada neste operador e nas funções EPS atuais, que são afins em P com E, S e theta fixos; não extrapolar para futuros operadores não lineares. Os efeitos são contrafactuais matemáticos, não impactos causais de políticas ou mudanças reais de produtividade.

## 4. Paridade funcional na interface existente

Manter modelo, ano e trajetória como eixos independentes. Adicionar seleção de descritor, atividade quando pertinente e modo original/experimental nos controles já existentes. A seleção de região deve preservar o recorte geográfico e os parâmetros de análise. Reutilizar as telas atuais de mapas, painéis sem mapa, dossiês, gráficos, confrontação e exportação, conforme o inventário inicial.

| Funcionalidade existente ou a confirmar | Extensão esperada |
|---|---|
| Mapa municipal e recortes regionais | Camadas dos quatro descritores brutos, normalizados e estado de cobertura; P/P*, R/R*, Delta_R individual e combinado |
| Dossiê municipal | Perfil completo, dados de origem, unidade, atividade, fórmula, pesos, k_i, cálculo original e experimental |
| Confrontação de modelos | Quatro modelos no mesmo município, ano e cenário, em suas escalas próprias |
| Trajetórias | Descritores, P e R em 2006/2017 quando comparáveis; cenários simulados em modo separado |
| Painéis e gráficos | Perfil e divergência entre descritores; distribuição de Delta_R em uma região; sem ranking competitivo |
| Configuração | Seleção dos indicadores, pesos e k_i em controles integrados ao padrão existente, com restauração da referência |
| API REST, MCP e exportações | Mesmos dados e operações disponíveis por contrato extensível, com proveniência, validade, parâmetros e versão |
| Episódios de investigação | Perfil antecedente disponível, congelado em t0, sem modificar episódios históricos; observações posteriores separadas |

Usar escalas sequenciais com unidade para descritores brutos e escala divergente centrada em zero para Delta_R, simétrica quando apropriado; permitir fixar limites para confrontos temporais. Ausências devem ter legenda própria, não cor de zero. Não rotular aumento de R experimental como melhoria real de resiliência. Não ordenar municípios competitivamente. Exibir cobertura, universo de referência, data, natureza observada/simulada e método. Manter os componentes visuais e as funcionalidades originais quando DPA estiver desligado.

## 5. Tratamento dos agregados regionais

Implementar dois modos distintos e claramente rotulados: (A) distribuição dos resultados municipais no recorte regional, com cobertura e estatísticas descritivas; (B) cálculo para a região como unidade de análise, agregando dados primários aditivos e compatíveis antes de calcular descritores e componentes EPS. Para um descritor X/Y, D_reg = soma(X_m)/soma(Y_m), nunca média simples das razões. Não agregar observações com unidades, atividades ou universos incompatíveis. Não incluir municípios duplicados; reportar cobertura da união regional e eventual alteração de limites entre anos. Se faltarem dados, sinalizar resultado parcial ou indisponível; um subconjunto comum deve ser explicitamente identificado nas comparações.

Para R regional, calcular e, d e b a partir de totais elegíveis, então as componentes e o operador do modelo; se a operação não tiver definição regional documentada, apresentar somente o modo A. Em particular, não aplicar automaticamente a transformação por percentis municipais do REF-001 à região; qualquer referência de escala regional deve ser explicitamente definida e versionada. A média de R municipal não equivale em geral ao R da região. Não inferir emergência regional dessa diferença.

## 6. Entregas e ordem de execução

1. Inventário versionado do repositório, funcionalidades e variáveis, incluindo lacunas e cobertura por período e atividade. Relatar a revisão de referência e a estratégia de migração.
2. ETL e catálogo de descritores, com dados brutos, estados de validade e testes de unidade. Reutilizar dados existentes onde comprovadamente compatíveis.
3. Operador DPA independente, compartilhado pelos quatro modelos no núcleo C++26. Executar o experimento Python de referência como fixture, confrontar os resultados e manter o cálculo original intacto.
4. Integrar seleção, camadas e visualizações municipais e regionais aos fluxos existentes. Garantir exploração descritiva mesmo quando não houver cobertura para R experimental.
5. Estender REST, MCP e exportação, sem quebrar consumidores atuais. Registrar cenários reproduzíveis e parâmetros congelados; nunca sobrescrever resultados originais.
6. Executar sobre o universo de 497 municípios e períodos possíveis, reportando válidos, indisponíveis, proxies e resultados parciais. Não fabricar cobertura. Demonstrar ao menos um município e um recorte regional com dados auditados, ou relatar bloqueio fundamentado.
7. Entregar relatório técnico com commit, migrações, fontes, cobertura, testes, limitações, exemplos reproduzíveis e capturas da interface. Atualizar documentação científica DPA em revisão posterior, sem modificar automaticamente a especificação principal.

## 7. Critérios de aceitação

- Regressão dos quatro modelos originais e identidade exata com pesos nulos; nenhuma mutação das observações e episódios anteriores.
- Reprodução do teste independente de Bagé/2017 (descritores sintéticos, 28 resultados) e confronto C++/Python dentro de tolerância documentada.
- Testes de pesos, meias-saturações, zero válido, ausências, supressão, denominador zero, negativos, não finitos e incompatibilidades.
- Testes de efeitos individuais positivos, negativos e nulos, e da soma dos efeitos com parâmetros fixos; rastrear compartilhamento de numerador V entre indicadores.
- Autonomia municipal sob parâmetros fixos (exceto dependência histórica explicitada do REF-001); mudanças em outro município não recalibram automaticamente a variante.
- Testes de agregação regional a partir de totais, cobertura, incompatibilidade de unidades, duplicidade e distinção entre saída regional e média municipal.
- Paridade entre interface, API, MCP e exportações para uma mesma configuração; ausência de ranking e preservação de todas as operações existentes.
- Separação explícita entre observação, proxy, simulação, efeito matemático e evidência empírica de resiliência.

## 8. Referências de trabalho e limites

- METIS-ESP-MOD-001 v0.3.2 (arquivo fornecido; SHA-256 `8c924916d07f19ff7be305176a8117ea40cfcab5bc8e0a595ad6b354b8c63971`).
- METIS-ESP-DPA-001 v0.1.0 (SHA-256 `9019b4fd13a001fd454112cefd5293317c4853f2a5448a7d3db873eaaafe8aa6`).
- METIS-EXP-DPA-001 v0.1.0.py (SHA-256 `555d7c7dc57794c4da541e75ec895aee30dc2c4900e5a9ca33da56c187645c3d`) e CSV correspondente.

A instrução adota provisoriamente o operador de composição convexa, parâmetros explícitos e nomenclatura DPA. Não constitui homologação científica, confirmação da disponibilidade das variáveis ou auditoria da versão atual do repositório. Não há autorização implícita para substituir modelos, alterar resultados históricos ou declarar resiliência emergente.

**Histórico:** v0.1.0 — primeira instrução operacional; consolida a especificação DPA e o teste aritmético em um plano integrado de implementação.
