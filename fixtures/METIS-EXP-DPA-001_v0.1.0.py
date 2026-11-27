#!/usr/bin/env python3
"""METIS-EXP-DPA-001 v0.1.0 — teste aritmético independente, sem dependências.
Base EPS: METIS-ESP-MOD-001 v0.3.2, Bagé 2017.
Descritores: razões relativas sintéticas da METIS-ESP-DPA-001 v0.1.0,
introduzidas como escores hipotéticos, NÃO como observações de Bagé.
Não valida empiricamente R, nem executa o núcleo do MÉTIS.
Uso: python3 METIS-EXP-DPA-001_v0.1.0.py [saida.csv]
"""
import csv
import math
import sys
from pathlib import Path

A, N, F, V, T, O, C = 365428, 185738, 28375, 444983000, 1127, 374, 504
e, b, d = (N+F)/A, (O+C)/T, V/A
E, S = .5+e, 25*b
k, q10, q90 = 1500, 7.27298934926942, 8.93207610159435
p50 = 50*d/(d+k)
models = {
    'EPS-REF-001': (50, 50*min(1,max(0,(math.log1p(d)-q10)/(q90-q10))), lambda p: E*(p+S)),
    'EPS-EXP-002': (100, 2*p50, lambda p: .33*100*e+.33*p+.34*50*b),
    'EPS-EXP-003': (50, p50, lambda p: E*(p+S)+.5*p*S/50),
    'EPS-EXP-004': (50, p50, lambda p: E*(p+S)),
}
# D/k_i: relative hypothetical values with k_i = illustrative initial D.
ratios = {'trab': 1.50, 'tec': 1.28, 'fis': 1.10, 'econ_desp': .75}

def mix(p, scale, weights, values):
    if not all(math.isfinite(w) and w >= 0 for w in weights.values()) or sum(weights.values()) > 1:
        raise ValueError('pesos invalidos')
    result = (1-sum(weights.values()))*p
    for key,w in weights.items():
        if w == 0:
            continue
        # Missing descriptor with active weight invalidates scenario.
        x = values.get(key)
        if x is None or not math.isfinite(x) or x < 0:
            raise ValueError(f'descritor indisponivel ou invalido: {key}')
        result += scale*w*x/(1+x)
    return result

scenarios = {'base': {}, **{key:{key:.1} for key in ratios},
             'tres':{key:.1 for key in ('trab','tec','fis')},
             'quatro':{key:.1 for key in ratios}}
refs = [21.149982,47.365593,49.841472,45.478122]
rows=[]
for (model,(scale,p,calc)), ref in zip(models.items(),refs):
    base=calc(p)
    assert abs(base-ref)<1e-6, (model,base,ref)
    assert mix(p,scale,{}, {}) == p
    assert mix(p,scale,{'trab':0}, {}) == p
    effects={}
    for name,weights in scenarios.items():
        pp=mix(p,scale,weights,ratios)
        assert 0<=pp<=scale
        rr=calc(pp)
        effects[name]=rr-base
        rows.append(dict(modelo=model,municipio_base='4301602',ano_base=2017,
            cenario=name,natureza='base_documentada' if name=='base' else 'escores_sinteticos',
            peso_trab=weights.get('trab',0),peso_tec=weights.get('tec',0),
            peso_fis=weights.get('fis',0),peso_econ_desp=weights.get('econ_desp',0),
            P_base=p,P_experimental=pp,R_base=base,R_experimental=rr,delta_R=rr-base))
    assert math.isclose(effects['tres'],sum(effects[key] for key in ('trab','tec','fis')),abs_tol=1e-10)
    assert math.isclose(effects['quatro'],sum(effects[key] for key in ratios),abs_tol=1e-10)
    for values in ({}, {'trab':-1}, {'trab':float('nan')}):
        try: mix(p,scale,{'trab':.1}, values)
        except ValueError: pass
        else: raise AssertionError('entrada invalida aceita')
    assert 0<=mix(p,scale,{'trab':1},{'trab':0})<=scale
    if p>0: assert calc(mix(p,scale,{'trab':.1},{'trab':0}))<base

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_suffix('.csv')
with out.open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(f'{len(rows)} resultados; verificacoes aritmeticas passaram: {out}')
