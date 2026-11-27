#include "resiliencia/model.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <tuple>

namespace resiliencia {
namespace {
bool ok(const std::optional<double>& x) { return x && std::isfinite(*x) && *x >= 0; }
double clip(double x, double lo, double hi) { return std::clamp(x, lo, hi); }
}

double escala_produtiva_modelo(const std::string& modelo) {
    return (modelo == MODELO_EXP_002) ? 100.0 : 50.0;
}

double avaliar_resiliencia_com_p(double E, double P, double S, const ParametrosExperimento& params) {
    if (!(std::isfinite(E) && std::isfinite(P) && std::isfinite(S) && E > 0 && P >= 0 && S >= 0)) {
        throw std::invalid_argument("Componentes E, P, S invalidos para avaliacao de R");
    }
    if (params.modelo == MODELO_EXP_002) {
        if (!(std::isfinite(params.we) && std::isfinite(params.wp) && std::isfinite(params.ws))) {
            throw std::invalid_argument("Pesos we, wp, ws devem ser finitos");
        }
        return params.we * E + params.wp * P + params.ws * S;
    }
    if (params.modelo == MODELO_EXP_003) {
        if (!std::isfinite(params.lambda_interativo)) {
            throw std::invalid_argument("Parametro lambda_interativo deve ser finito");
        }
        const double sinergia = params.lambda_interativo * (P * S / 50.0);
        return E * (P + S) + sinergia;
    }
    return estado(E, P, S);
}

double combinar_produtividade_dpa(double p_base, double escala_p, const DescritoresDPA& d, const ParametrosDPA& dpa) {
    if (!std::isfinite(p_base) || !std::isfinite(escala_p) || escala_p <= 0.0) {
        throw std::invalid_argument("Parametros p_base/escala_p invalidos no operador DPA");
    }
    const std::array<std::tuple<double, double, std::optional<double>, const char*>, 5> itens = {{
        {dpa.a_trabalho, dpa.k_trabalho, d.trabalho, "trabalho"},
        {dpa.a_tecnologia, dpa.k_tecnologia, d.tecnologia, "tecnologia"},
        {dpa.a_fisica, dpa.k_fisica, d.fisica, "fisica"},
        {dpa.a_econ_despesa, dpa.k_econ_despesa, d.econ_despesa, "econ_despesa"},
        {dpa.a_econ_terra, dpa.k_econ_terra, d.econ_terra, "econ_terra"},
    }};

    double soma_pesos = 0.0;
    for (const auto& [a, k, val, nome] : itens) {
        if (!std::isfinite(a) || a < 0.0) {
            throw std::invalid_argument(std::string("Peso DPA invalido para ") + nome);
        }
        if (!std::isfinite(k) || k <= 0.0) {
            throw std::invalid_argument(std::string("Parametro k_i invalido para ") + nome);
        }
        soma_pesos += a;
    }
    if (soma_pesos > 1.0 + 1e-12) {
        throw std::invalid_argument("Soma dos pesos DPA excede 1.0");
    }
    if (soma_pesos == 0.0) {
        return p_base;
    }

    double soma_az = 0.0;
    for (const auto& [a, k, val, nome] : itens) {
        if (a == 0.0) continue;
        if (!val.has_value() || !std::isfinite(*val) || *val < 0.0) {
            throw std::invalid_argument(std::string("Descritor DPA indisponivel ou invalido: ") + nome);
        }
        const double z = (*val) / (*val + k);
        soma_az += a * z;
    }

    const double peso_rem = std::max(0.0, 1.0 - soma_pesos);
    return peso_rem * p_base + escala_p * soma_az;
}

double estado(double E, double P, double S) {
    if (!(std::isfinite(E) && std::isfinite(P) && std::isfinite(S) && E > 0 && P >= 0 && S >= 0))
        throw std::invalid_argument("Estado invalido: E>0, P>=0, S>=0");
    return E * (P + S);
}

std::optional<double> densidade_monetaria(const RawMunicipio& m) {
    if (!(ok(m.area_ha) && *m.area_ha > 0 && ok(m.valor_producao_reais))) return {};
    return *m.valor_producao_reais / *m.area_ha;
}

Nota pontuar(const RawMunicipio& m, const ParametrosExperimento& params) {
    Nota n{m.codigo, m.nome, m.referencia, "dados_incompletos", params.modelo, {}, {}, {}, {}, {}, {}, params.k_produtiva};
    if (params.k_produtiva <= 0 || !std::isfinite(params.k_produtiva)) {
        throw std::invalid_argument("Parametro k_produtiva deve ser estritamente positivo");
    }

    if (!(ok(m.area_ha) && *m.area_ha > 0 && ok(m.pastagem_natural_ha) && ok(m.mata_natural_ha)
        && ok(m.valor_producao_reais) && ok(m.estabelecimentos) && *m.estabelecimentos > 0
        && ok(m.com_orientacao) && ok(m.associados))) return n;

    if (*m.pastagem_natural_ha + *m.mata_natural_ha > *m.area_ha + 1e-7
        || *m.com_orientacao > *m.estabelecimentos || *m.associados > *m.estabelecimentos) {
        n.status = "inconsistencia";
        return n;
    }

    const double e0 = clip((*m.pastagem_natural_ha + *m.mata_natural_ha) / *m.area_ha, 0, 1);
    const double dm = *m.valor_producao_reais / *m.area_ha;
    const double soc_base = (*m.com_orientacao + *m.associados) / *m.estabelecimentos;

    n.densidade_monetaria_ha = dm;
    n.ecol_indice = e0;

    if (params.modelo == MODELO_REF_001) {
        // EPS-REF-001 (Referencia historica E-P-S com percentis q10 e q90)
        const double E = 0.5 + e0;
        const double L = std::log1p(dm);
        const double P = (params.q90 > params.q10) ? 50.0 * clip((L - params.q10) / (params.q90 - params.q10), 0, 1) : 0.0;
        const double S = 25.0 * soc_base;
        n.ecologica = E;
        n.produtiva = P;
        n.social = S;
        n.resiliencia = estado(E, P, S);
    } else if (params.modelo == MODELO_EXP_002) {
        // EPS-EXP-002 (Aditivo Ponderado Linear)
        const double E_norm = 100.0 * e0;
        const double P_100 = 100.0 * (dm / (dm + params.k_produtiva));
        const double S_100 = 50.0 * soc_base;
        n.ecologica = E_norm;
        n.produtiva = P_100;
        n.social = S_100;
        n.resiliencia = params.we * E_norm + params.wp * P_100 + params.ws * S_100;
    } else if (params.modelo == MODELO_EXP_003) {
        // EPS-EXP-003 (Interativo com Acoplamento Cruzado)
        const double E = 0.5 + e0;
        const double P = 50.0 * (dm / (dm + params.k_produtiva));
        const double S = 25.0 * soc_base;
        n.ecologica = E;
        n.produtiva = P;
        n.social = S;
        const double sinergia = params.lambda_interativo * (P * S / 50.0);
        n.resiliencia = E * (P + S) + sinergia;
    } else {
        // EPS-EXP-004 / EPS-DIR-MUN-001 (Autonomo Municipal)
        const double E = 0.5 + e0;
        const double P = 50.0 * (dm / (dm + params.k_produtiva));
        const double S = 25.0 * soc_base;
        n.ecologica = E;
        n.produtiva = P;
        n.social = S;
        n.resiliencia = estado(E, P, S);
    }

    n.status = "experimental";
    return n;
}

std::vector<Nota> confrontar_modelos(const RawMunicipio& m, const ParametrosExperimento& params) {
    std::vector<Nota> resultados;
    const std::vector<std::string> modelos = {MODELO_REF_001, MODELO_EXP_002, MODELO_EXP_003, MODELO_EXP_004};
    for (const auto& mod : modelos) {
        ParametrosExperimento p = params;
        p.modelo = mod;
        resultados.push_back(pontuar(m, p));
    }
    return resultados;
}

NotaDPA pontuar_dpa(const RawMunicipio& m, const DescritoresDPA& d, const ParametrosExperimento& params, const ParametrosDPA& dpa) {
    // Validar pesos e parametros DPA primeiro (erros de configuracao sempre falham explicitamente)
    const double soma_pesos = dpa.a_trabalho + dpa.a_tecnologia + dpa.a_fisica + dpa.a_econ_despesa + dpa.a_econ_terra;
    for (double a : {dpa.a_trabalho, dpa.a_tecnologia, dpa.a_fisica, dpa.a_econ_despesa, dpa.a_econ_terra}) {
        if (!std::isfinite(a) || a < 0.0) throw std::invalid_argument("Peso DPA invalido");
    }
    for (double k : {dpa.k_trabalho, dpa.k_tecnologia, dpa.k_fisica, dpa.k_econ_despesa, dpa.k_econ_terra}) {
        if (!std::isfinite(k) || k <= 0.0) throw std::invalid_argument("Parametro k_i DPA invalido");
    }
    if (!std::isfinite(soma_pesos) || soma_pesos > 1.0 + 1e-12) {
        throw std::invalid_argument("Soma dos pesos DPA excede 1.0");
    }

    Nota base = pontuar(m, params);
    NotaDPA res{base, dpa.versao, {}, {}, {}, base.status};

    if (base.status != "experimental" || !base.ecologica || !base.produtiva || !base.social || !base.resiliencia) {
        return res;
    }

    if (soma_pesos == 0.0) {
        res.p_experimental = *base.produtiva;
        res.r_experimental = *base.resiliencia;
        res.delta_r = 0.0;
        res.status_dpa = "inativo";
        return res;
    }

    try {
        const double escala_p = escala_produtiva_modelo(params.modelo);
        const double p_star = combinar_produtividade_dpa(*base.produtiva, escala_p, d, dpa);
        const double r_star = avaliar_resiliencia_com_p(*base.ecologica, p_star, *base.social, params);
        res.p_experimental = p_star;
        res.r_experimental = r_star;
        res.delta_r = r_star - *base.resiliencia;
        res.status_dpa = "experimental_dpa";
    } catch (const std::invalid_argument&) {
        res.status_dpa = "dpa_indisponivel";
    }
    return res;
}

std::vector<NotaDPA> confrontar_modelos_dpa(const RawMunicipio& m, const DescritoresDPA& d, const ParametrosExperimento& params, const ParametrosDPA& dpa) {
    std::vector<NotaDPA> resultados;
    const std::vector<std::string> modelos = {MODELO_REF_001, MODELO_EXP_002, MODELO_EXP_003, MODELO_EXP_004};
    for (const auto& mod : modelos) {
        ParametrosExperimento p = params;
        p.modelo = mod;
        resultados.push_back(pontuar_dpa(m, d, p, dpa));
    }
    return resultados;
}
}
