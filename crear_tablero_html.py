"""Genera Tablero_YPF.html: tablero interactivo autocontenido (HTML + JavaScript + Chart.js incluido).
Uso: python crear_tablero_html.py   (requiere haber corrido generar_datasets_modelos.py)"""
import base64, json, subprocess, tempfile, tarfile
from pathlib import Path
import pandas as pd

AQUI = Path(__file__).resolve().parent
P = AQUI / "powerbi"
NOM = {"Nafta (premium) de más de 95 Ron": "Nafta premium", "Nafta (súper) entre 92 y 95 Ron": "Nafta súper"}
corto = lambda s: NOM.get(s, s)
rd = lambda n: pd.read_csv(P / n)

ce = rd("ypf_vs_resto_celdas.csv")
rm = rd("precios_reales_mensual.csv")
rs = rd("ypf_vs_resto_resumen.csv")
ra = rd("ypf_vs_resto_region_anio.csv")
va = rd("variacion_real_producto.csv")
pj = rd("proyeccion_2027.csv")
mu = rd("ypf_muestra_estaciones_region_mes.csv")
mc = rd("matriz_confusion.csv")
fa = rd("fact_precios.csv", ) if False else None
R = json.load(open(AQUI / "modelos_y_datos" / "resumen.json", encoding="utf-8"))
ev = R["evaluacion_2026"]

sh = mu[mu.fecha_mes >= "2025-01-01"].groupby("fecha_mes").agg(y=("estaciones_ypf", "sum"), t=("estaciones_total", "sum")).reset_index()
niv = pj.groupby(["escenario", "fecha_mes", "producto"]).precio_referencia_proyectado.first().reset_index()
cm = mc[mc.ensayo == "Evaluacion 2026"].pivot(index="clase_real", columns="clase_predicha", values="cantidad")
DATA = {
    "celdas": [dict(m=r.fecha_mes[:7], p=corto(r.producto), r=r.region, d=round(r.dif_pct, 2), n=int(r.n_YPF)) for r in ce.itertuples()],
    "ci": [dict(n=r.nivel, g=corto(r.grupo), c=int(r.celdas), d=r.dif_pct, lo=None if pd.isna(r.ic95_inf) else r.ic95_inf,
                hi=None if pd.isna(r.ic95_sup) else r.ic95_sup, pc=r.pct_celdas_ypf_mas_barata) for r in rs.itertuples()],
    "ra": [dict(r=r.region, a=int(r.anio), d=r.dif_pct, c=int(r.celdas)) for r in ra.itertuples()],
    "real": [dict(m=r.fecha_mes[:7], p=corto(r.producto), nom=round(r.precio_mediano_nominal), re=round(r.precio_mediano_real)) for r in rm.itertuples()],
    "var": [dict(p=corto(r.producto), a=r.var_real_2025_pct, b=r.var_real_2026_pct, t=r.var_real_total_pct, nom=r.var_nominal_total_pct) for r in va.itertuples()],
    "proy": [dict(e=r.escenario, m=r.fecha_mes[:7], p=corto(r.producto), v=round(r.precio_referencia_proyectado)) for r in niv.itertuples()],
    "infl": {e: float(pj[pj.escenario == e].inflacion_anual_supuesta_pct.iloc[0]) for e in ["Bajo", "Base", "Alto"]},
    "share": [dict(m=r.fecha_mes[:7], v=round(r.y / r.t * 100, 1)) for r in sh.itertuples()],
    "met": {"mae": ev["regresion"]["rf_real_constante_ipc_conocido"]["mae"], "mae_t": ev["regresion"]["rf_precio_pronosticado"]["mae"],
            "r2": ev["regresion"]["rf_real_constante_ipc_conocido"]["r2"], "base": ev["regresion"]["baseline_ultimo_mes_producto"]["mae"],
            **{k: ev["clasificacion"]["random_forest"][k] for k in ["exactitud", "precision_cara", "recall_cara", "f1_cara", "auc"]},
            "base_ex": ev["clasificacion"]["baseline_clase_frecuente"]["exactitud"]},
    "cm": cm.values.tolist(),
    "ctl": rd("auditoria_controles.csv").to_dict("records"),
    "cob": rd("auditoria_cobertura.csv").to_dict("records"),
    "regiones": sorted(ce.region.unique()), "productos": sorted(corto(x) for x in ce.producto.unique()),
}
DATA["productos"] = sorted(set(DATA["productos"]) | {d["p"] for d in DATA["real"]})


def chartjs() -> str:
    """Chart.js 4.4.1 (UMD) incluido dentro del HTML para que funcione sin internet."""
    cache = AQUI / ".cache_chartjs.js"
    if not cache.exists():
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["npm", "pack", "chart.js@4.4.1", "--silent"], cwd=t, check=True)
            tgz = next(Path(t).glob("*.tgz"))
            with tarfile.open(tgz) as tf:
                cache.write_bytes(tf.extractfile("package/dist/chart.umd.js").read())
    return cache.read_text(encoding="utf-8")


def b64(ruta):
    return base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""


html = (AQUI / "plantilla_tablero.html").read_text(encoding="utf-8")
html = (html.replace("__DATA__", json.dumps(DATA, ensure_ascii=False, separators=(",", ":")))
        .replace("__CHARTJS__", chartjs()).replace("__LOGO__", b64(AQUI / "logo_ypf_blanco.png")))
salida = AQUI / "Tablero_YPF.html"
salida.write_text(html, encoding="utf-8")
print(salida, f"{salida.stat().st_size / 1e6:.2f} MB")
