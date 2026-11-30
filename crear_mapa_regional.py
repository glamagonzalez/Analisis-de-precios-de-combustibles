"""Genera Mapa_Regional_YPF.html: mapa de Argentina por region + comparacion de banderas (autocontenido).
Uso: python crear_mapa_regional.py  (despues de generar_datasets_modelos.py; usa Chart.js cacheado por crear_tablero_html.py)"""
import base64, json, math, unicodedata
from pathlib import Path
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
P = AQUI / "powerbi"
norm = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().upper().strip()
f = pd.read_csv(P / "fact_precios.csv", usecols=["anio", "idempresa", "empresabandera", "producto", "provincia", "region", "precio_relativo", "clase_texto"])
ra, rs = pd.read_csv(P / "ypf_vs_resto_region_anio.csv"), pd.read_csv(P / "ypf_vs_resto_resumen.csv")
prov2reg = f.groupby("provincia").region.agg(lambda s: s.mode().iat[0]).to_dict()

# ---- mapa: proyeccion simple (longitud corregida por latitud) -> rutas SVG por provincia
gj = json.load(open(AQUI / "datos_mapa" / "provinciasargentina.geojson", encoding="utf-8"))
k = math.cos(math.radians(40))
pts = [(lon * k, -lat) for ft in gj["features"] for ring in ft["geometry"]["coordinates"] for lon, lat in ring]
x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
esc = 17
W, H = (max(p[0] for p in pts) - x0) * esc, (max(p[1] for p in pts) - y0) * esc
paths, cent = [], {}
for ft in gj["features"]:
    n = norm(ft["properties"]["nombre"]); reg = prov2reg.get(n)
    d = ""
    for ring in ft["geometry"]["coordinates"]:
        d += "M" + "L".join(f"{(lon * k - x0) * esc:.1f},{(-lat - y0) * esc:.1f}" for lon, lat in ring) + "Z"
    xs = [(lon * k - x0) * esc for ring in ft["geometry"]["coordinates"] for lon, lat in ring]
    ys = [(-lat - y0) * esc for ring in ft["geometry"]["coordinates"] for lon, lat in ring]
    area = (max(xs) - min(xs)) * (max(ys) - min(ys))
    c = cent.setdefault(reg, [0, 0, 0]); c[0] += np.mean([min(xs), max(xs)]) * area; c[1] += np.mean([min(ys), max(ys)]) * area; c[2] += area
    paths.append({"n": ft["properties"]["nombre"], "r": reg, "d": d})
labels = [{"r": r, "x": round(v[0] / v[2]), "y": round(v[1] / v[2])} for r, v in cent.items() if r]

# ---- diferencia YPF vs resto por region y anio
diff = {}
for r in ra.itertuples():
    diff.setdefault(r.region, {})[str(r.anio)] = {"d": r.dif_pct, "c": int(r.celdas)}
for r in rs[rs.nivel == "Region"].itertuples():
    diff.setdefault(r.grupo, {})["Todos"] = {"d": r.dif_pct, "c": int(r.celdas), "lo": None if pd.isna(r.ic95_inf) else r.ic95_inf, "hi": None if pd.isna(r.ic95_sup) else r.ic95_sup}
tot = rs[(rs.nivel == "Total") & (rs.grupo == "Mes x producto x region")].iloc[0]
diff["Total"] = {"Todos": {"d": tot.dif_pct, "c": int(tot.celdas), "lo": tot.ic95_inf, "hi": tot.ic95_sup}}
for r in rs[rs.nivel == "Anio"].itertuples():
    diff["Total"][r.grupo] = {"d": r.dif_pct, "c": int(r.celdas), "lo": r.ic95_inf, "hi": r.ic95_sup}

# ---- comparacion por bandera (muestra de estaciones, indice de precio, % Cara)
top = [b for b in f.empresabandera.value_counts().index if b != "YPF"][:4]
NB = {"SHELL C.A.P.S.A.": "Shell", "AXION": "Axion", "PUMA": "Puma", "BLANCA": "Blancas", "DAPSA S.A.": "Dapsa", "GULF": "Gulf", "REFINOR": "Refinor"}
f["b"] = f.empresabandera.map(lambda b: "YPF" if b == "YPF" else NB.get(b, b.title()) if b in top else "Otras")
f["g"] = f.producto.map(lambda p: "Nafta" if p.startswith("Nafta") else "Gasoil" if p.startswith("Gas Oil") else "GNC")
f["cara"] = (f.clase_texto == "Cara") * 100.0
bandera = []
for reg in ["Total"] + sorted(f.region.unique()):
    for yr in ["Todos", "2025", "2026"]:
        for g in ["Total", "Nafta", "Gasoil", "GNC"]:
            s = f[((f.region == reg) | (reg == "Total")) & ((yr == "Todos") | (f.anio.astype(str) == yr)) & ((f.g == g) | (g == "Total"))]
            if s.empty: continue
            a = s.groupby("b").agg(est=("idempresa", "nunique"), reg=("idempresa", "size"), idx=("precio_relativo", "mean"), cara=("cara", "mean"))
            for b, r in a.iterrows():
                bandera.append({"r": reg, "y": yr, "g": g, "b": b, "e": int(r.est), "n": int(r.reg), "i": round(r.idx * 100, 1), "c": round(r.cara, 1)})

DATA = {"paths": paths, "labels": labels, "vb": [round(W), round(H)], "regs": sorted(f.region.unique()), "diff": diff, "band": bandera, "top": ["YPF"] + [NB.get(b, b.title()) for b in top] + ["Otras"]}
html = (AQUI / "plantilla_mapa.html").read_text(encoding="utf-8")
b64 = lambda p: base64.b64encode(p.read_bytes()).decode() if p.exists() else ""
html = (html.replace("__DATA__", json.dumps(DATA, ensure_ascii=False, separators=(",", ":"))).replace("__CHARTJS__", (AQUI / ".cache_chartjs.js").read_text(encoding="utf-8"))
        .replace("__LOGO__", b64(AQUI / "logo_ypf_blanco.png")))
out = AQUI / "Mapa_Regional_YPF.html"; out.write_text(html, encoding="utf-8"); print(out, f"{out.stat().st_size / 1e6:.2f} MB", "| sin region:", [p["n"] for p in paths if not p["r"]])
