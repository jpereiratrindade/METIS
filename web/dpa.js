(function () {
  "use strict";

  const STATE = {
    catalogo: null,
    modelo: "EPS-EXP-004",
    ano: 2017,
    regionalizacao_id: "MUNICIPAL",
    camada: "desligado",
    base_monetaria: "brl_2017_ipca",
    fis_id: "fis_soja_t_ha",
    a_trab: 0.0,
    a_tec: 0.0,
    a_fis: 0.0,
    a_econ_desp: 0.0,
    k_trab: 50000.0,
    k_tec: 500000.0,
    k_fis: 3.0,
    k_econ_desp: 1.5,
    municipio_codigo: "4301602",
    ultimo_lote: null,
    ultimo_regional: null,
    ultimo_dossie: null,
  };

  function fmt(val, dec = 2) {
    if (val === null || val === undefined || !Number.isFinite(Number(val))) return "—";
    return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }

  function qsDpa() {
    const p = new URLSearchParams({
      ano: String(STATE.ano),
      modelo: STATE.modelo,
      base_monetaria: STATE.base_monetaria,
      fis_id: STATE.fis_id,
      a_trab: String(STATE.a_trab),
      a_tec: String(STATE.a_tec),
      a_fis: String(STATE.a_fis),
      a_econ_desp: String(STATE.a_econ_desp),
      k_trab: String(STATE.k_trab),
      k_tec: String(STATE.k_tec),
      k_fis: String(STATE.k_fis),
      k_econ_desp: String(STATE.k_econ_desp),
    });
    return p.toString();
  }

  async function fetchJson(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  function badgeEstado(st) {
    const map = {
      calculavel: ["#dcfce7", "#166534", "calculável"],
      ausente: ["#f1f5f9", "#475569", "ausente"],
      suprimido: ["#fef3c7", "#92400e", "suprimido (sigilo)"],
      denominador_zero: ["#fee2e2", "#991b1b", "denom. zero"],
      inconsistente: ["#fee2e2", "#991b1b", "inconsistente"],
    };
    const [bg, fg, lbl] = map[st] || ["#f1f5f9", "#475569", st || "—"];
    return `<span style="display:inline-block;padding:1px 6px;border-radius:4px;font-size:0.70rem;font-weight:600;background:${bg};color:${fg};">${lbl}</span>`;
  }

  function buildControlsHtml(prefix) {
    return `
      <div class="dpa-toolbar" style="margin-top:14px;padding:14px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;">
          <div>
            <strong style="color:#0f172a;font-size:0.92rem;">Laboratório Experimental DPA — Descritores de Produtividade</strong>
            <span style="display:block;font-size:0.75rem;color:#475569;">Pesos zerados recuperam exatamente os modelos EPS originais. ΔR representa efeito contrafactual matemático (não impacto causal).</span>
          </div>
          <div style="display:flex;gap:8px;align-items:center;">
            <button type="button" id="${prefix}-dpa-reset" style="padding:5px 10px;border:1px solid #94a3b8;background:#fff;border-radius:6px;font-size:0.76rem;cursor:pointer;font-weight:600;">Restaurar referência (pesos = 0)</button>
            <button type="button" id="${prefix}-dpa-export" style="padding:5px 10px;border:1px solid #0f766e;background:#0f766e;color:#fff;border-radius:6px;font-size:0.76rem;cursor:pointer;font-weight:600;">Exportar JSON</button>
          </div>
        </div>

        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;margin-bottom:10px;">
          <div>
            <label style="display:block;font-size:0.72rem;font-weight:700;color:#334155;margin-bottom:3px;">Recorte Territorial (Regionalização)</label>
            <select id="${prefix}-dpa-regiao" class="triaxial-select" style="width:100%;font-size:0.78rem;">
              <option value="MUNICIPAL">Municípios (497 unidades)</option>
              <option value="IBGE_RG_IMEDIATA_2017">Regiões Geográficas Imediatas (IBGE 2017)</option>
              <option value="IBGE_RG_INTERMEDIARIA_2017">Regiões Geográficas Intermediárias (IBGE 2017)</option>
              <option value="IBGE_MICRORREGIAO_1990">Microrregiões (IBGE 1990 · histórica)</option>
              <option value="IBGE_MESORREGIAO_1990">Mesorregiões (IBGE 1990 · histórica)</option>
            </select>
          </div>
          <div>
            <label style="display:block;font-size:0.72rem;font-weight:700;color:#334155;margin-bottom:3px;">Base Monetária (V*)</label>
            <select id="${prefix}-dpa-base" class="triaxial-select" style="width:100%;font-size:0.78rem;">
              <option value="brl_2017_ipca">BRL 2017 (corrigido IPCA dez/2006→2017)</option>
              <option value="nominal">Nominal (valores correntes do censo)</option>
            </select>
          </div>
          <div>
            <label style="display:block;font-size:0.72rem;font-weight:700;color:#334155;margin-bottom:3px;">Descritor Físico (Q_i / A_i ou B_i)</label>
            <select id="${prefix}-dpa-fis" class="triaxial-select" style="width:100%;font-size:0.78rem;">
              <option value="fis_soja_t_ha">Soja em grão (t/ha)</option>
              <option value="fis_milho_t_ha">Milho em grão (t/ha)</option>
              <option value="fis_arroz_t_ha">Arroz em casca (t/ha)</option>
              <option value="fis_trigo_t_ha">Trigo em grão (t/ha)</option>
              <option value="fis_feijao_preto_t_ha">Feijão preto (t/ha)</option>
              <option value="fis_fumo_t_ha">Fumo em folha seca (t/ha)</option>
              <option value="fis_mandioca_t_ha">Mandioca (t/ha)</option>
              <option value="fis_leite_l_vaca">Leite de vaca (litros/vaca)</option>
            </select>
          </div>
          <div>
            <label style="display:block;font-size:0.72rem;font-weight:700;color:#334155;margin-bottom:3px;">Camada / Visualização</label>
            <select id="${prefix}-dpa-camada" class="triaxial-select" style="width:100%;font-size:0.78rem;">
              <option value="desligado">DPA desligado (R original)</option>
              <option value="trabalho">Trabalho (V*/L)</option>
              <option value="tecnologica">Tecnológica proxy (V*/M)</option>
              <option value="economica">Econômica (V/G)</option>
              <option value="fisica">Física (atividade selecionada)</option>
              <option value="r_experimental">R* experimental</option>
              <option value="delta_r">ΔR (R* − R)</option>
            </select>
          </div>
        </div>

        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;">
          <label style="font-size:0.74rem;color:#334155;" title="Peso a_trab na composição convexa P*. Quando 0, recupera o modelo original.">
            Peso Trabalho (a_trab): <strong id="${prefix}-lbl-a-trab">0.00</strong>
            <input type="range" id="${prefix}-a-trab" min="0" max="0.25" step="0.05" value="0" style="width:100%;">
          </label>
          <label style="font-size:0.74rem;color:#334155;" title="Peso a_tec (proxy por trator V*/M).">
            Peso Tec. Proxy (a_tec): <strong id="${prefix}-lbl-a-tec">0.00</strong>
            <input type="range" id="${prefix}-a-tec" min="0" max="0.25" step="0.05" value="0" style="width:100%;">
          </label>
          <label style="font-size:0.74rem;color:#334155;" title="Peso a_fis (rendimento físico Q_i/A_i ou Q_i/B_i da atividade selecionada).">
            Peso Física (a_fis): <strong id="${prefix}-lbl-a-fis">0.00</strong>
            <input type="range" id="${prefix}-a-fis" min="0" max="0.25" step="0.05" value="0" style="width:100%;">
          </label>
          <label style="font-size:0.74rem;color:#334155;" title="Peso a_econ_desp (razão produção/despesas V/G, não representa lucro).">
            Peso Econ. V/G (a_econ): <strong id="${prefix}-lbl-a-econ">0.00</strong>
            <input type="range" id="${prefix}-a-econ" min="0" max="0.25" step="0.05" value="0" style="width:100%;">
          </label>
        </div>
        <details style="margin-top:10px;padding:8px 10px;background:#ffffff;border:1px solid #e2e8f0;border-radius:6px;font-size:0.74rem;color:#334155;">
          <summary style="cursor:pointer;font-weight:700;color:#0f172a;">Como ler e operar o Laboratório DPA e as Regionalizações</summary>
          <ul style="margin:6px 0 0 18px;padding:0;line-height:1.5;">
            <li><strong>Pesos zerados (referência):</strong> com <code>a_i = 0.00</code>, <code>P* = P</code> e <code>R* = R</code> exatamente como nos modelos EPS originais.</li>
            <li><strong>Ativação experimental:</strong> aumente qualquer peso <code>a_i</code> para recomputar <code>P*</code>, <code>R*</code> e <code>ΔR = R* − R</code> diretamente no núcleo C++26. O mapa e o Diagnóstico Territorial atualizam juntos.</li>
            <li><strong>Estados dos dados:</strong> <em>ausente</em>, <em>suprimido (sigilo IBGE X)</em> e <em>denom. zero</em> nunca são convertidos em zero. Se um descritor ativo estiver indisponível no município, <code>R*</code> não é fabricado (<code>dpa_indisponivel</code>).</li>
            <li><strong>Regionalizações (Modos A e B):</strong> <em>Modo A</em> resume a distribuição dos municípios da região (mediana, cobertura); <em>Modo B</em> agrega os totais primários (<code>D_reg = ∑X_m / ∑Y_m</code>). No <code>EPS-REF-001</code>, percentis municipais não são aplicados automaticamente à região.</li>
          </ul>
        </details>
      </div>
    `;
  }

  function bindControls(prefix, onChange) {
    const syncSlider = (id, key, lbl) => {
      const el = document.getElementById(`${prefix}-${id}`);
      if (!el) return;
      el.addEventListener("input", () => {
        STATE[key] = parseFloat(el.value);
        const l = document.getElementById(`${prefix}-${lbl}`);
        if (l) l.textContent = STATE[key].toFixed(2);
      });
      el.addEventListener("change", () => {
        const hasW = (STATE.a_trab + STATE.a_tec + STATE.a_fis + STATE.a_econ_desp) > 0;
        if (hasW && STATE.camada !== "delta_r" && STATE.camada !== "r_experimental") {
          STATE.camada = "r_experimental";
          const camSel = document.getElementById(`${prefix}-dpa-camada`);
          if (camSel) camSel.value = "r_experimental";
        }
        onChange();
      });
    };
    syncSlider("a-trab", "a_trab", "lbl-a-trab");
    syncSlider("a-tec", "a_tec", "lbl-a-tec");
    syncSlider("a-fis", "a_fis", "lbl-a-fis");
    syncSlider("a-econ", "a_econ_desp", "lbl-a-econ");

    const bindSel = (id, key) => {
      const el = document.getElementById(`${prefix}-${id}`);
      if (!el) return;
      el.addEventListener("change", () => {
        STATE[key] = el.value;
        if (key === "fis_id") {
          const kDefaults = {
            fis_soja_t_ha: 3.0, fis_milho_t_ha: 5.0, fis_arroz_t_ha: 7.0,
            fis_trigo_t_ha: 2.5, fis_feijao_preto_t_ha: 1.5, fis_fumo_t_ha: 2.0,
            fis_mandioca_t_ha: 15.0, fis_leite_l_vaca: 3000.0,
          };
          STATE.k_fis = kDefaults[STATE.fis_id] || 3.0;
          // Se o usuário trocou o descritor físico com a camada desligada e a_fis=0,
          // ativa a visualização do descritor físico para resposta imediata no mapa.
          if (STATE.camada === "desligado" && STATE.a_fis === 0) {
            STATE.camada = "fisica";
            const camSel = document.getElementById(`${prefix}-dpa-camada`);
            if (camSel) camSel.value = "fisica";
          }
        }
        onChange();
      });
    };
    bindSel("dpa-regiao", "regionalizacao_id");
    bindSel("dpa-base", "base_monetaria");
    bindSel("dpa-fis", "fis_id");
    bindSel("dpa-camada", "camada");

    const resetBtn = document.getElementById(`${prefix}-dpa-reset`);
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        STATE.a_trab = 0; STATE.a_tec = 0; STATE.a_fis = 0; STATE.a_econ_desp = 0;
        for (const [id, lbl] of [["a-trab", "lbl-a-trab"], ["a-tec", "lbl-a-tec"], ["a-fis", "lbl-a-fis"], ["a-econ", "lbl-a-econ"]]) {
          const s = document.getElementById(`${prefix}-${id}`);
          const l = document.getElementById(`${prefix}-${lbl}`);
          if (s) s.value = "0";
          if (l) l.textContent = "0.00";
        }
        onChange();
      });
    }

    const expBtn = document.getElementById(`${prefix}-dpa-export`);
    if (expBtn) {
      expBtn.addEventListener("click", () => {
        const payload = {
          exportado_em: new Date().toISOString(),
          configuracao: { ...STATE, catalogo: undefined, ultimo_lote: undefined, ultimo_regional: undefined, ultimo_dossie: undefined },
          regional: STATE.ultimo_regional,
          dossie_municipal: STATE.ultimo_dossie,
          lote_resumo: STATE.ultimo_lote ? { total: STATE.ultimo_lote.total_municipios, amostra: STATE.ultimo_lote.municipios.slice(0, 10) } : null,
        };
        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `metis_dpa_${STATE.ano}_${STATE.modelo}.json`;
        a.click();
      });
    }
  }

  function renderRegionalHtml(regData) {
    if (!regData || !regData.regioes) return "";
    const rows = regData.regioes.map((r) => {
      const ma = r.modo_a_distribuicao_municipal;
      const mb = r.modo_b_unidade_regional;
      const dr = ma.delta_r ? fmt(ma.delta_r.mediana, 3) : "—";
      const rReg = mb.eps && mb.eps.resiliencia_regiao !== undefined ? fmt(mb.eps.resiliencia_regiao, 3) : (mb.eps ? mb.eps.status : "—");
      const drReg = mb.eps && mb.eps.delta_r_regiao !== undefined ? fmt(mb.eps.delta_r_regiao, 3) : "—";
      return `
        <tr>
          <td style="padding:6px 8px;font-weight:600;color:#0f172a;">${r.regiao_nome} <span style="color:#64748b;font-weight:400;">(${r.total_municipios} mun.)</span></td>
          <td style="padding:6px 8px;text-align:center;">${ma.cobertura_r}</td>
          <td style="padding:6px 8px;text-align:right;">${ma.resiliencia ? fmt(ma.resiliencia.mediana, 2) : "—"}</td>
          <td style="padding:6px 8px;text-align:right;">${dr}</td>
          <td style="padding:6px 8px;text-align:right;">${fmt(mb.descritores.trabalho?.valor, 0)}</td>
          <td style="padding:6px 8px;text-align:right;">${fmt(mb.descritores.fisica?.valor, 2)}</td>
          <td style="padding:6px 8px;text-align:right;">${rReg}</td>
          <td style="padding:6px 8px;text-align:right;">${drReg}</td>
        </tr>
      `;
    }).join("");

    return `
      <div style="margin-top:12px;">
        <div style="font-size:0.78rem;color:#334155;margin-bottom:6px;">
          <strong>${regData.regionalizacao.nome}</strong> (${regData.regionalizacao.natureza_temporal}) ·
          Modo A = distribuição municipal | Modo B = totais primários agregados (<code>D_reg = ∑X_m/∑Y_m</code>). Sem ranking competitivo.
        </div>
        <div style="overflow-x:auto;max-height:320px;border:1px solid #e2e8f0;border-radius:8px;">
          <table class="comp-table" style="width:100%;font-size:0.76rem;border-collapse:collapse;">
            <thead style="background:#f1f5f9;position:sticky;top:0;">
              <tr>
                <th style="padding:7px 8px;text-align:left;">Região</th>
                <th style="padding:7px 8px;text-align:center;">Cobertura R</th>
                <th style="padding:7px 8px;text-align:right;">Modo A: Mediana R</th>
                <th style="padding:7px 8px;text-align:right;">Modo A: Mediana ΔR</th>
                <th style="padding:7px 8px;text-align:right;">Modo B: V*/L (R$/p)</th>
                <th style="padding:7px 8px;text-align:right;">Modo B: Física</th>
                <th style="padding:7px 8px;text-align:right;">Modo B: R_reg</th>
                <th style="padding:7px 8px;text-align:right;">Modo B: ΔR_reg</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderDossieDpaHtml(dossie) {
    if (!dossie || !dossie["2017"]) return "<p style='font-size:0.8rem;color:#64748b;'>Selecione um município para visualizar o perfil DPA.</p>";
    const d17 = dossie["2017"];
    const d06 = dossie["2006"];
    const slots = [
      ["trabalho", "Trabalho (V*/L)", "R$/pessoa"],
      ["tecnologica", "Tecnológica proxy (V*/M)", "R$/trator"],
      ["economica", "Econômica (V/G)", "razão", "econ_despesa"],
      ["fisica", `Física (${STATE.fis_id.replace("fis_", "")})`, "unid. atividade"],
    ];

    const descRows = slots.map(([k, label, unit, altKey]) => {
      const key = altKey || k;
      const v17 = d17.descritores[key];
      const v06 = d06 ? d06.descritores[key] : null;
      return `
        <tr>
          <td style="padding:6px 8px;font-weight:600;">${label} ${v17?.eh_proxy ? '<span style="font-size:0.68rem;color:#92400e;background:#fef3c7;padding:1px 4px;border-radius:3px;">proxy</span>' : ""}</td>
          <td style="padding:6px 8px;text-align:right;">${fmt(v06?.valor, 2)} <span style="font-size:0.7rem;color:#64748b;">(${fmt(v06?.numerador_bruto, 0)} / ${fmt(v06?.denominador_bruto, 0)})</span></td>
          <td style="padding:6px 8px;text-align:center;">${badgeEstado(v06?.estado_validade)}</td>
          <td style="padding:6px 8px;text-align:right;">${fmt(v17?.valor, 2)} <span style="font-size:0.7rem;color:#64748b;">(${fmt(v17?.numerador_bruto, 0)} / ${fmt(v17?.denominador_bruto, 0)})</span></td>
          <td style="padding:6px 8px;text-align:center;">${badgeEstado(v17?.estado_validade)}</td>
        </tr>
      `;
    }).join("");

    const activeYearData = STATE.ano === 2006 ? d06 : d17;
    const mods = Array.isArray(activeYearData?.avaliacao) ? activeYearData.avaliacao : [];
    const modRows = mods.map((m) => `
      <tr>
        <td style="padding:6px 8px;font-weight:600;">${m.modelo}</td>
        <td style="padding:6px 8px;text-align:right;">${fmt(m.produtiva, 3)}</td>
        <td style="padding:6px 8px;text-align:right;">${fmt(m.p_experimental, 3)}</td>
        <td style="padding:6px 8px;text-align:right;">${fmt(m.resiliencia, 3)}</td>
        <td style="padding:6px 8px;text-align:right;">${fmt(m.r_experimental, 3)}</td>
        <td style="padding:6px 8px;text-align:right;font-weight:700;color:${(m.delta_r || 0) >= 0 ? '#0f766e' : '#b91c1c'};">${m.delta_r !== null ? (m.delta_r >= 0 ? '+' : '') + fmt(m.delta_r, 4) : '—'}</td>
        <td style="padding:6px 8px;text-align:center;">${m.status_dpa}</td>
      </tr>
    `).join("");

    return `
      <div style="margin-top:10px;">
        <h4 style="margin:6px 0;font-size:0.86rem;color:#0f172a;">Trajetória dos Descritores — ${d17.municipio} (${d17.codigo_ibge})</h4>
        <div style="overflow-x:auto;">
          <table class="comp-table" style="width:100%;font-size:0.78rem;">
            <thead style="background:#f1f5f9;">
              <tr>
                <th style="padding:6px 8px;text-align:left;">Descritor</th>
                <th style="padding:6px 8px;text-align:right;">2006 (num / den)</th>
                <th style="padding:6px 8px;text-align:center;">Estado 2006</th>
                <th style="padding:6px 8px;text-align:right;">2017 (num / den)</th>
                <th style="padding:6px 8px;text-align:center;">Estado 2017</th>
              </tr>
            </thead>
            <tbody>${descRows}</tbody>
          </table>
        </div>
        <h4 style="margin:12px 0 6px;font-size:0.86rem;color:#0f172a;">Confrontação R original × R* experimental (${STATE.ano} · núcleo C++26)</h4>
        <div style="overflow-x:auto;">
          <table class="comp-table" style="width:100%;font-size:0.78rem;">
            <thead style="background:#f1f5f9;">
              <tr>
                <th style="padding:6px 8px;text-align:left;">Modelo</th>
                <th style="padding:6px 8px;text-align:right;">P original</th>
                <th style="padding:6px 8px;text-align:right;">P* exp.</th>
                <th style="padding:6px 8px;text-align:right;">R original</th>
                <th style="padding:6px 8px;text-align:right;">R* exp.</th>
                <th style="padding:6px 8px;text-align:right;">ΔR (R* − R)</th>
                <th style="padding:6px 8px;text-align:center;">Estado DPA</th>
              </tr>
            </thead>
            <tbody>${modRows}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  async function initMapa() {
    const bench = document.querySelector(".triaxial-bench-card");
    const carto = document.querySelector(".cartography-card");
    if (!bench || !carto) return;

    const ctrlWrap = document.createElement("div");
    ctrlWrap.innerHTML = buildControlsHtml("map");
    bench.appendChild(ctrlWrap);

    const outCard = document.createElement("section");
    outCard.className = "dash-card";
    outCard.style.marginTop = "20px";
    outCard.innerHTML = `
      <div class="dash-card-title">
        <span>Investigação DPA — Cobertura Estadual, Dossiê e Agregação Regional</span>
        <span class="score-tag" id="map-dpa-status">C++26 · Pesos = 0</span>
      </div>
      <div id="map-dpa-output" style="font-size:0.82rem;color:#475569;">Carregando catálogo DPA...</div>
    `;
    carto.insertAdjacentElement("afterend", outCard);

    const selModel = document.getElementById("select-model");
    const selYear = document.getElementById("select-year");
    if (selModel) STATE.modelo = selModel.value || "EPS-EXP-004";
    if (selYear) STATE.ano = parseInt(selYear.value || "2017", 10);

    const refresh = async () => {
      const out = document.getElementById("map-dpa-output");
      const badge = document.getElementById("map-dpa-status");
      if (selModel) STATE.modelo = selModel.value || STATE.modelo;
      if (selYear) STATE.ano = parseInt(selYear.value || String(STATE.ano), 10);
      try {
        const q = qsDpa();
        const [lote, reg] = await Promise.all([
          fetchJson(`/api/v1/dpa/municipios?${q}`),
          STATE.regionalizacao_id !== "MUNICIPAL"
            ? fetchJson(`/api/v1/dpa/regionais?regionalizacao_id=${encodeURIComponent(STATE.regionalizacao_id)}&${q}`)
            : Promise.resolve(null),
        ]);
        STATE.ultimo_lote = lote;
        STATE.ultimo_regional = reg;
        STATE._byIbge = new Map((lote.municipios || []).map((m) => [m.codigo_ibge, m]));
        const ativos = [STATE.a_trab, STATE.a_tec, STATE.a_fis, STATE.a_econ_desp].filter((x) => x > 0).length;
        if (badge) badge.textContent = `${STATE.modelo} · ${STATE.ano} · ${ativos > 0 ? "DPA ativo" : "Pesos = 0 (referência)"}`;
        if (typeof window.metisRenderMap === "function") window.metisRenderMap();
        if (typeof window.metisRefreshDetail === "function") window.metisRefreshDetail();

        let html = `<div style="display:flex;flex-wrap:wrap;gap:14px;padding:8px 10px;background:#f1f5f9;border-radius:6px;margin-bottom:8px;">
          <span><strong>Municípios avaliados:</strong> ${lote.total_municipios}</span>
          <span><strong>Base monetária:</strong> ${STATE.base_monetaria}</span>
          <span><strong>Camada ativa:</strong> ${STATE.camada}</span>
        </div>`;
        if (reg) {
          html += renderRegionalHtml(reg);
        } else {
          const validDr = lote.municipios.filter((m) => m.avaliacao && m.avaliacao.delta_r !== null).map((m) => m.avaliacao.delta_r);
          const meanDr = validDr.length ? validDr.reduce((a, b) => a + b, 0) / validDr.length : 0;
          const fisCalc = lote.municipios.filter((m) => m.descritores?.fisica?.estado_validade === "calculavel").length;
          const fisSup = lote.municipios.filter((m) => m.descritores?.fisica?.estado_validade === "suprimido").length;
          const fisZero = lote.municipios.filter((m) => m.descritores?.fisica?.estado_validade === "denominador_zero").length;
          const fisAus = lote.municipios.length - fisCalc - fisSup - fisZero;
          html += `<p style="margin:6px 0;">
            Cobertura EPS/DPA: <strong>${validDr.length}/497</strong> · Média ΔR: <strong>${fmt(meanDr, 4)}</strong><br/>
            Descritor físico (<code>${STATE.fis_id}</code>): <strong>${fisCalc}</strong> calculáveis, <strong>${fisSup}</strong> suprimidos (X), <strong>${fisZero}</strong> denom. zero, <strong>${fisAus}</strong> ausentes.
          </p>`;
        }
        out.innerHTML = html;
      } catch (e) {
        if (out) out.innerHTML = `<span style="color:#b91c1c;">Erro ao consultar API DPA: ${e.message}</span>`;
      }
    };

    bindControls("map", refresh);
    if (selModel) selModel.addEventListener("change", refresh);
    if (selYear) selYear.addEventListener("change", refresh);
    refresh();
  }

  async function initDashboard() {
    const selMun = document.getElementById("select-municipio");
    const selModel = document.getElementById("dash-select-model");
    const selYear = document.getElementById("dash-select-year");
    const confrontTbody = document.getElementById("dash-confront-tbody");
    if (!confrontTbody) return;
    const confrontSection = confrontTbody.closest("section");

    const sec = document.createElement("section");
    sec.className = "dash-card";
    sec.style.marginBottom = "24px";
    sec.innerHTML = `
      <div class="dash-card-title">
        <span>Laboratório DPA — Produtividades, Trajetória 2006/2017 e Investigação Regional</span>
        <span class="score-tag" id="dash-dpa-status">C++26 · Pesos = 0</span>
      </div>
      ${buildControlsHtml("dash")}
      <div id="dash-dpa-dossie" style="margin-top:12px;">Carregando dossiê DPA...</div>
      <div id="dash-dpa-regional" style="margin-top:14px;"></div>
    `;
    confrontSection.insertAdjacentElement("afterend", sec);

    const refresh = async () => {
      if (selMun && selMun.value) STATE.municipio_codigo = selMun.value;
      if (selModel && selModel.value) STATE.modelo = selModel.value;
      if (selYear && selYear.value) STATE.ano = parseInt(selYear.value, 10);
      const dossieEl = document.getElementById("dash-dpa-dossie");
      const regEl = document.getElementById("dash-dpa-regional");
      const badge = document.getElementById("dash-dpa-status");
      try {
        const q = qsDpa();
        const [dossie, reg] = await Promise.all([
          fetchJson(`/api/v1/dpa/municipios/${STATE.municipio_codigo}/dossie?${q}`),
          STATE.regionalizacao_id !== "MUNICIPAL"
            ? fetchJson(`/api/v1/dpa/regionais?regionalizacao_id=${encodeURIComponent(STATE.regionalizacao_id)}&${q}`)
            : Promise.resolve(null),
        ]);
        STATE.ultimo_dossie = dossie;
        STATE.ultimo_regional = reg;
        const ativos = [STATE.a_trab, STATE.a_tec, STATE.a_fis, STATE.a_econ_desp].filter((x) => x > 0).length;
        if (badge) badge.textContent = `${STATE.modelo} · ${STATE.ano} · ${ativos > 0 ? "DPA ativo" : "Pesos = 0 (referência)"}`;
        if (dossieEl) dossieEl.innerHTML = renderDossieDpaHtml(dossie);
        if (regEl) regEl.innerHTML = reg ? renderRegionalHtml(reg) : "";
      } catch (e) {
        if (dossieEl) dossieEl.innerHTML = `<span style="color:#b91c1c;">Erro ao consultar API DPA: ${e.message}</span>`;
      }
    };

    bindControls("dash", refresh);
    if (selMun) selMun.addEventListener("change", refresh);
    if (selModel) selModel.addEventListener("change", refresh);
    if (selYear) selYear.addEventListener("change", refresh);
    refresh();
  }

  window.METIS_DPA = {
    getState: () => STATE,
    hasActiveWeights: () => (STATE.a_trab + STATE.a_tec + STATE.a_fis + STATE.a_econ_desp) > 0,
    isMapOverridden: () => STATE.camada !== "desligado" || (STATE.a_trab + STATE.a_tec + STATE.a_fis + STATE.a_econ_desp) > 0,
    getEval: (code) => {
      const m = STATE._byIbge?.get(code);
      if (!m) return null;
      const ev = Array.isArray(m.avaliacao) ? m.avaliacao[0] : m.avaliacao;
      return { ...ev, descritores: m.descritores };
    },
    getMapValue: (code) => {
      const m = STATE._byIbge?.get(code);
      if (!m) return null;
      const ev = Array.isArray(m.avaliacao) ? m.avaliacao[0] : m.avaliacao;
      const cam = STATE.camada === "desligado" ? "r_experimental" : STATE.camada;
      if (cam === "r_experimental") return ev?.r_experimental ?? null;
      if (cam === "delta_r") return ev?.delta_r ?? null;
      const slot = cam === "economica" ? "econ_despesa" : cam;
      const d = m.descritores?.[slot];
      return d && d.estado_validade === "calculavel" ? d.valor : null;
    },
    getLegendInfo: () => {
      const cam = STATE.camada === "desligado" ? "r_experimental" : STATE.camada;
      const labels = {
        r_experimental: ["Resiliência Experimental (R*)", false, ""],
        delta_r: ["Efeito Experimental ΔR (R* − R)", true, ""],
        trabalho: ["Produtividade do Trabalho (V*/L)", false, "R$/pessoa"],
        tecnologica: ["Prod. Tecnológica Proxy (V*/M)", false, "R$/trator"],
        economica: ["Razão Econômica (V/G)", false, "razão"],
        fisica: [`Produtividade Física (${STATE.fis_id.replace("fis_", "")})`, false, ""],
      };
      const [title, diverging, unit] = labels[cam] || ["DPA", false, ""];
      const vals = [];
      if (STATE._byIbge) {
        for (const code of STATE._byIbge.keys()) {
          const v = window.METIS_DPA.getMapValue(code);
          if (v !== null && Number.isFinite(v)) vals.push(v);
        }
      }
      vals.sort((a, b) => a - b);
      const min = vals.length ? vals[Math.floor(vals.length * 0.02)] : 0;
      const max = vals.length ? vals[Math.floor(vals.length * 0.98)] : 1;
      const absMax = vals.length ? Math.max(Math.abs(min), Math.abs(max), 0.1) : 1;
      return { cam, title, diverging, unit, min: diverging ? -absMax : min, max: diverging ? absMax : Math.max(max, min + 1e-6) };
    },
  };

  document.addEventListener("DOMContentLoaded", () => {
    if (document.querySelector(".cartography-card")) initMapa();
    if (document.getElementById("dash-confront-tbody")) initDashboard();
  });
})();
