#include "resiliencia/model.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace resiliencia;

static void check(bool b, const std::string& msg) {
    if(!b) throw std::runtime_error("Teste falhou: " + msg);
}

int main() {
    try {
        // 1. Equação de estado R = E * (P + S)
        check(std::abs(estado(0.7, 35, 30) - 45.5) < 1e-9, "amortecimento E<1");
        check(std::abs(estado(1.0, 35, 30) - 65.0) < 1e-9, "neutralidade E=1");
        check(std::abs(estado(1.3, 35, 30) - 84.5) < 1e-9, "amplificacao E>1");
        
        bool failure = false;
        try { (void)estado(0, 1, 2); } catch(...) { failure = true; }
        check(failure, "E=0 invalido (E deve ser estritamente positivo)");

        // 2. Parametrização independente de P: P(k) = 50 * dm / (dm + k)
        ParametrosExperimento params{MODELO_EXP_004};
        params.k_produtiva = 1500.0;
        
        // Quando dm = 0 => P = 0
        RawMunicipio m_zero{"TEST-ZERO", "ZeroProd", "2017", 1000, 300, 200, 0, 100, 40, 40};
        auto n_zero = pontuar(m_zero, params);
        check(n_zero.status == "experimental", "status experimental para zero");
        check(std::abs(*n_zero.densidade_monetaria_ha - 0.0) < 1e-12, "dm = 0");
        check(std::abs(*n_zero.produtiva - 0.0) < 1e-12, "P = 0 quando dm = 0");

        // Quando dm = k (1500 R$/ha) => P = 25.0 (exatamente meio da escala)
        RawMunicipio m_k{"TEST-K", "PontoMedio", "2017", 100, 30, 20, 150000, 50, 20, 20}; // VP/A = 150000/100 = 1500 R$/ha
        auto n_k = pontuar(m_k, params);
        check(std::abs(*n_k.densidade_monetaria_ha - 1500.0) < 1e-12, "dm == k");
        check(std::abs(*n_k.produtiva - 25.0) < 1e-12, "P == 25 quando dm == k");

        // 3. INVARIANTE METODOLÓGICA FUNDAMENTAL (Critério 1 do METIS-DIR-MUN-001):
        // "A alteração dos dados de outro município não poderá modificar o resultado calculado para o município em análise"
        RawMunicipio munA{"4300001", "Municipio A", "2017", 50000, 20000, 10000, 75000000, 500, 200, 150};
        auto notaA_isolado = pontuar(munA, params);

        // Simulamos uma lista de outros municípios com dados heterogêneos e variantes
        std::vector<RawMunicipio> universo_cenario_1 = {
            munA,
            {"4300002", "Municipio B1", "2017", 10000, 5000, 1000, 10000000, 100, 30, 40},
            {"4300003", "Municipio C1", "2017", 200000, 150000, 20000, 500000000, 2000, 800, 1200}
        };
        auto notaA_cenario_1 = pontuar(universo_cenario_1[0], params);

        // Alteramos drasticamente os municípios B e C (mudança de valores em 1000x)
        std::vector<RawMunicipio> universo_cenario_2 = {
            munA,
            {"4300002", "Municipio B_Alterado", "2017", 999999, 10, 10, 999999999, 10, 1, 1},
            {"4300003", "Municipio C_Alterado", "2017", 500, 10, 10, 100, 5, 0, 0}
        };
        auto notaA_cenario_2 = pontuar(universo_cenario_2[0], params);

        check(std::abs(*notaA_isolado.resiliencia - *notaA_cenario_1.resiliencia) < 1e-15, "Invariancia Cenario 1");
        check(std::abs(*notaA_isolado.resiliencia - *notaA_cenario_2.resiliencia) < 1e-15, "Invariancia Cenario 2");
        check(std::abs(*notaA_isolado.produtiva - *notaA_cenario_2.produtiva) < 1e-15, "Invariancia P Cenario 2");
        check(std::abs(*notaA_isolado.ecologica - *notaA_cenario_2.ecologica) < 1e-15, "Invariancia E Cenario 2");
        check(std::abs(*notaA_isolado.social - *notaA_cenario_2.social) < 1e-15, "Invariancia S Cenario 2");

        // 4. Parâmetro inválido (k <= 0) deve ser rejeitado
        bool rejeitou_k_invalido = false;
        try {
            ParametrosExperimento p_inv{MODELO_EXP_004};
            p_inv.k_produtiva = 0.0;
            pontuar(munA, p_inv);
        } catch(const std::invalid_argument&) {
            rejeitou_k_invalido = true;
        }
        check(rejeitou_k_invalido, "Rejeicao de k <= 0");

        // 5. Inconsistência e dados incompletos
        RawMunicipio mun_inconsistente = munA;
        mun_inconsistente.com_orientacao = 600; // mais que estabelecimentos (500)
        check(pontuar(mun_inconsistente, params).status == "inconsistencia", "Deteccao de inconsistencia");

        RawMunicipio mun_incompleto = munA;
        mun_incompleto.valor_producao_reais = std::nullopt; // dado ausente
        auto nota_inc = pontuar(mun_incompleto, params);
        check(nota_inc.status == "dados_incompletos", "Deteccao de dados incompletos");
        check(!nota_inc.produtiva.has_value(), "Dado ausente nao vira zero em P");
        check(!nota_inc.resiliencia.has_value(), "Dado ausente nao vira zero em R");

        // 6. Testes do Catálogo Multimodelo (METIS-DIR-MULTI-002)
        ParametrosExperimento p_ref{MODELO_REF_001};
        auto n_ref = pontuar(munA, p_ref);
        check(n_ref.modelo == MODELO_REF_001, "modelo REF-001 identificado");
        check(n_ref.resiliencia.has_value() && *n_ref.resiliencia > 0, "R valido em REF-001");

        ParametrosExperimento p_aditivo{MODELO_EXP_002};
        p_aditivo.we = 0.33; p_aditivo.wp = 0.33; p_aditivo.ws = 0.34;
        auto n_aditivo = pontuar(munA, p_aditivo);
        check(n_aditivo.modelo == MODELO_EXP_002, "modelo EXP-002 identificado");
        check(n_aditivo.resiliencia.has_value() && *n_aditivo.resiliencia > 0, "R valido em EXP-002");

        ParametrosExperimento p_interativo{MODELO_EXP_003};
        p_interativo.lambda_interativo = 0.5;
        auto n_interativo = pontuar(munA, p_interativo);
        check(n_interativo.modelo == MODELO_EXP_003, "modelo EXP-003 identificado");
        check(*n_interativo.resiliencia > *notaA_isolado.resiliencia, "EXP-003 acopla sinergia positiva");

        // Confronto multimodelo para o município
        auto confronto = confrontar_modelos(munA, params);
        check(confronto.size() == 4, "confronto retorna exatamente 4 modelos do catalogo");
        check(confronto[0].modelo == MODELO_REF_001, "confronto[0] e REF-001");
        check(confronto[1].modelo == MODELO_EXP_002, "confronto[1] e EXP-002");
        check(confronto[2].modelo == MODELO_EXP_003, "confronto[2] e EXP-003");
        check(confronto[3].modelo == MODELO_EXP_004, "confronto[3] e EXP-004");

        // 7. Testes do Operador DPA (METIS-DIR-DPA-001 v0.1.0 & METIS-EXP-DPA-001 v0.1.0)
        // 7a. Identidade exata com pesos nulos, mesmo sem descritores
        DescritoresDPA d_vazio{};
        ParametrosDPA dpa_zero{};
        for (const auto& nd : confrontar_modelos_dpa(munA, d_vazio, params, dpa_zero)) {
            check(nd.status_dpa == "inativo", "DPA com pesos zero deve ficar inativo");
            check(std::abs(*nd.p_experimental - *nd.base.produtiva) < 1e-15, "P* == P com pesos zero");
            check(std::abs(*nd.r_experimental - *nd.base.resiliencia) < 1e-15, "R* == R com pesos zero");
            check(std::abs(*nd.delta_r) < 1e-15, "Delta_R == 0 com pesos zero");
        }

        // 7b. Reproducao de Bage/2017 (METIS-EXP-DPA-001 v0.1.0)
        RawMunicipio bage{"4301602", "Bagé", "2017", 365428.0, 185738.0, 28375.0, 444983000.0, 1127.0, 374.0, 504.0};
        DescritoresDPA d_bage{1.50, 1.28, 1.10, 0.75, std::nullopt};
        struct RefBage { std::string mod; double r_base, r_trab, r_tec, r_fis, r_econ, r_tres, r_quatro; };
        const std::vector<RefBage> refs_bage = {
            {MODELO_REF_001, 21.149981960354275, 24.407753669145063, 24.198189407176063, 23.99406837279068, 23.476961752347695, 30.300047528403255, 32.62702732039668},
            {MODELO_EXP_002, 47.36559283650651,  47.86698349729946,  47.73961507624682,  47.61555492587089, 47.30126921158517,  48.49096782640416,  48.42664420148282},
            {MODELO_EXP_003, 49.841472401771426, 50.814389653820676, 50.56723919032301,  50.32650821938373, 49.71665642633754,  52.02519225998457,  51.90037628455069},
            {MODELO_EXP_004, 45.478121726124805, 46.30307945833854,  46.09351519636954,  45.88939416198416, 45.37228754154117,  47.32974536444263,  47.223911179858995},
        };
        for (const auto& rb : refs_bage) {
            ParametrosExperimento pb{rb.mod};
            auto nb = pontuar_dpa(bage, d_bage, pb, dpa_zero);
            check(std::abs(*nb.base.resiliencia - rb.r_base) < 1e-10, "Bage base " + rb.mod);

            ParametrosDPA pt = dpa_zero; pt.a_trabalho = 0.1;
            auto nt = pontuar_dpa(bage, d_bage, pb, pt);
            check(std::abs(*nt.r_experimental - rb.r_trab) < 1e-10, "Bage trab " + rb.mod);

            ParametrosDPA pc = dpa_zero; pc.a_tecnologia = 0.1;
            auto nc = pontuar_dpa(bage, d_bage, pb, pc);
            check(std::abs(*nc.r_experimental - rb.r_tec) < 1e-10, "Bage tec " + rb.mod);

            ParametrosDPA pf = dpa_zero; pf.a_fisica = 0.1;
            auto nf = pontuar_dpa(bage, d_bage, pb, pf);
            check(std::abs(*nf.r_experimental - rb.r_fis) < 1e-10, "Bage fis " + rb.mod);

            ParametrosDPA pe = dpa_zero; pe.a_econ_despesa = 0.1;
            auto ne = pontuar_dpa(bage, d_bage, pb, pe);
            check(std::abs(*ne.r_experimental - rb.r_econ) < 1e-10, "Bage econ_desp " + rb.mod);

            ParametrosDPA p3 = dpa_zero; p3.a_trabalho = 0.1; p3.a_tecnologia = 0.1; p3.a_fisica = 0.1;
            auto n3 = pontuar_dpa(bage, d_bage, pb, p3);
            check(std::abs(*n3.r_experimental - rb.r_tres) < 1e-10, "Bage tres " + rb.mod);
            check(std::abs(*n3.delta_r - (*nt.delta_r + *nc.delta_r + *nf.delta_r)) < 1e-10, "Aditividade tres " + rb.mod);

            ParametrosDPA p4 = p3; p4.a_econ_despesa = 0.1;
            auto n4 = pontuar_dpa(bage, d_bage, pb, p4);
            check(std::abs(*n4.r_experimental - rb.r_quatro) < 1e-10, "Bage quatro " + rb.mod);
            check(std::abs(*n4.delta_r - (*nt.delta_r + *nc.delta_r + *nf.delta_r + *ne.delta_r)) < 1e-10, "Aditividade quatro " + rb.mod);
        }

        // 7c. Zero valido, ausencia/negativo/NaN com peso ativo e validacao de parametros
        ParametrosDPA dpa_trab = dpa_zero; dpa_trab.a_trabalho = 0.1;
        auto n_d0 = pontuar_dpa(bage, DescritoresDPA{0.0, {}, {}, {}, {}}, ParametrosExperimento{MODELO_EXP_004}, dpa_trab);
        check(n_d0.status_dpa == "experimental_dpa" && *n_d0.delta_r < 0.0, "Zero valido reduz P* quando P > 0");

        auto n_missing = pontuar_dpa(bage, d_vazio, ParametrosExperimento{MODELO_EXP_004}, dpa_trab);
        check(n_missing.status_dpa == "dpa_indisponivel" && !n_missing.r_experimental.has_value(), "Ausencia com peso > 0 nao calcula R*");

        auto n_neg = pontuar_dpa(bage, DescritoresDPA{-1.0, {}, {}, {}, {}}, ParametrosExperimento{MODELO_EXP_004}, dpa_trab);
        check(n_neg.status_dpa == "dpa_indisponivel", "Descritor negativo invalido nao calcula R*");

        bool rejeitou_soma_pesos = false;
        try {
            ParametrosDPA p_bad = dpa_zero; p_bad.a_trabalho = 0.6; p_bad.a_tecnologia = 0.5;
            (void)pontuar_dpa(bage, d_bage, params, p_bad);
        } catch (const std::invalid_argument&) { rejeitou_soma_pesos = true; }
        check(rejeitou_soma_pesos, "Rejeita soma dos pesos > 1");

        bool rejeitou_k_dpa = false;
        try {
            ParametrosDPA p_bad = dpa_zero; p_bad.k_trabalho = 0.0;
            (void)pontuar_dpa(bage, d_bage, params, p_bad);
        } catch (const std::invalid_argument&) { rejeitou_k_dpa = true; }
        check(rejeitou_k_dpa, "Rejeita k_i <= 0 no DPA");

        std::cout << "✓ Todos os testes de invariancia, catalogo multimodelo e operador DPA aprovados com sucesso.\n";
        return 0;
    } catch(const std::exception& e) {
        std::cerr << "ERRO: " << e.what() << "\n";
        return 1;
    }
}
