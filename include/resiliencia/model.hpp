#pragma once
#include <optional>
#include <string>
#include <vector>

namespace resiliencia {

inline constexpr const char* MODELO_REF_001 = "EPS-REF-001";
inline constexpr const char* MODELO_EXP_002 = "EPS-EXP-002";
inline constexpr const char* MODELO_EXP_003 = "EPS-EXP-003";
inline constexpr const char* MODELO_EXP_004 = "EPS-EXP-004";
inline constexpr const char* DEFAULT_MODEL_VERSION = "EPS-REF-001/0.1.0";

struct RawMunicipio {
    std::string codigo, nome, referencia;
    std::optional<double> area_ha, pastagem_natural_ha, mata_natural_ha;
    std::optional<double> valor_producao_reais;
    std::optional<double> estabelecimentos, com_orientacao, associados;
};

struct ParametrosExperimento {
    std::string modelo = "EPS-REF-001";

    // Parametros para EPS-REF-001 (calibracao historica estadual via percentis)
    double q10 = 7.27298934926942;
    double q90 = 8.93207610159435;

    // Parametro de escala k (R$/ha) para funcoes de saturacao (usado em EXP-002, EXP-003, EXP-004)
    double k_produtiva = 1500.0;

    // Pesos da hipotese aditiva linear (EPS-EXP-002)
    double we = 0.33, wp = 0.33, ws = 0.34;

    // Intensidade da sinergia socio-produtiva interativa (EPS-EXP-003)
    double lambda_interativo = 0.5;
};

struct Nota {
    std::string codigo, nome, referencia, status;
    std::string modelo;
    std::optional<double> densidade_monetaria_ha; // dm = VP / A (R$/ha)
    std::optional<double> ecol_indice;            // e = (pastagem + mata) / A
    std::optional<double> ecologica;              // E
    std::optional<double> produtiva;              // P
    std::optional<double> social;                 // S
    std::optional<double> resiliencia;            // R
    double k_utilizado = 0.0;
};

struct DescritoresDPA {
    std::optional<double> trabalho;      // D_trab (ex.: V*/L)
    std::optional<double> tecnologia;    // D_tec (ex.: V*/K_s ou proxy V*/M)
    std::optional<double> fisica;        // D_fis (ex.: Q_i/A_i ou Q_i/B_i)
    std::optional<double> econ_despesa;  // D_econ_desp (ex.: V/G)
    std::optional<double> econ_terra;    // D_econ_terra (ex.: V*/A, opt-in)
};

struct ParametrosDPA {
    std::string versao = "DPA-OP-001/0.1.0";
    double a_trabalho = 0.0;
    double a_tecnologia = 0.0;
    double a_fisica = 0.0;
    double a_econ_despesa = 0.0;
    double a_econ_terra = 0.0;
    double k_trabalho = 1.0;
    double k_tecnologia = 1.0;
    double k_fisica = 1.0;
    double k_econ_despesa = 1.0;
    double k_econ_terra = 1.0;

    bool tem_peso_ativo() const {
        return a_trabalho > 0.0 || a_tecnologia > 0.0 || a_fisica > 0.0
            || a_econ_despesa > 0.0 || a_econ_terra > 0.0;
    }
};

struct NotaDPA {
    Nota base;
    std::string versao_operador;
    std::optional<double> p_experimental; // P*_j
    std::optional<double> r_experimental; // R*_j
    std::optional<double> delta_r;        // R*_j - R_j
    std::string status_dpa;               // "inativo", "experimental_dpa", "dpa_indisponivel", ou base.status
};

std::optional<double> densidade_monetaria(const RawMunicipio& m);
double escala_produtiva_modelo(const std::string& modelo);
double avaliar_resiliencia_com_p(double E, double P, double S, const ParametrosExperimento& params);
double combinar_produtividade_dpa(double p_base, double escala_p, const DescritoresDPA& d, const ParametrosDPA& dpa);
Nota pontuar(const RawMunicipio& m, const ParametrosExperimento& params);
NotaDPA pontuar_dpa(const RawMunicipio& m, const DescritoresDPA& d, const ParametrosExperimento& params, const ParametrosDPA& dpa);
std::vector<Nota> confrontar_modelos(const RawMunicipio& m, const ParametrosExperimento& params);
std::vector<NotaDPA> confrontar_modelos_dpa(const RawMunicipio& m, const DescritoresDPA& d, const ParametrosExperimento& params, const ParametrosDPA& dpa);
double estado(double E, double P, double S);
}

