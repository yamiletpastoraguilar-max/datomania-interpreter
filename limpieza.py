"""Lectura y organización automática de datos desordenados."""
import csv
import io
import re
import unicodedata

import numpy as np
import pandas as pd

FALTANTES = {"", "na", "n/a", "nan", "null", "none", "-", "--", "?", "s/d", "sd", "nd", "n.d.",
             "sin dato", "sin datos", "#n/a", "no registrado"}

TIPOS = ["Cuantitativa continua", "Cuantitativa discreta", "Cualitativa nominal",
         "Cualitativa ordinal", "Fecha", "Texto/Identificador"]

ESCALAS_ORDINALES = [
    ["muy bajo", "bajo", "medio", "alto", "muy alto"],
    ["bajo", "medio", "alto"],
    ["malo", "regular", "bueno", "muy bueno", "excelente"],
    ["deficiente", "regular", "bueno", "excelente"],
    ["nunca", "casi nunca", "a veces", "casi siempre", "siempre"],
    ["totalmente en desacuerdo", "en desacuerdo", "neutral", "de acuerdo", "totalmente de acuerdo"],
    ["inicial", "primaria", "secundaria", "tecnico", "superior", "posgrado"],
    ["leve", "moderado", "severo"],
    ["pequeno", "mediano", "grande"],
    ["desaprobado", "aprobado", "sobresaliente"],
    ["ninguno", "poco", "regular", "mucho"],
]


def sin_tilde(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn")


def _clave(s) -> str:
    return re.sub(r"\s+", " ", sin_tilde(s).casefold()).strip()


# ------------------------------------------------------------------ lectura
def decodificar(b: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("latin-1")


def _a_df(filas) -> pd.DataFrame:
    m = max(len(f) for f in filas)
    return pd.DataFrame([list(f) + [None] * (m - len(f)) for f in filas], dtype=object)


def _delimitador(lineas):
    mejor = None
    for d in ["\t", ";", "|", ","]:
        cuentas = [l.count(d) for l in lineas]
        moda = max(set(cuentas), key=cuentas.count)
        if moda == 0:
            continue
        frac = cuentas.count(moda) / len(lineas)
        if frac >= 0.7 and (mejor is None or frac > mejor[1]):
            mejor = (d, frac)
    return mejor


def _clave_valor(lineas):
    pat = re.compile(r"^\s*([^:=\t;|]{1,40}?)\s*[:=]\s*(.+?)\s*$")
    coinc = [pat.match(l) for l in lineas]
    ok = [m for m in coinc if m and re.search(r"[A-Za-zÁ-ú]", m.group(1))]
    if len(ok) < 4 or len(ok) / len(lineas) < 0.6:
        return None
    registros, actual = [], {}
    for m in coinc:
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()
        if k in actual:
            registros.append(actual)
            actual = {}
        actual[k] = v
    if actual:
        registros.append(actual)
    if len(registros) < 2:
        return None
    claves = list(dict.fromkeys(k for r in registros for k in r))
    return _a_df([claves] + [[r.get(k) for k in claves] for r in registros])


def leer_texto(texto: str) -> pd.DataFrame:
    """Convierte texto pegado (CSV, tabulado, columnas con espacios, 'campo: valor') en tabla cruda."""
    lineas = [l for l in texto.replace("\r", "").split("\n") if l.strip()]
    if not lineas:
        return pd.DataFrame()
    det = _delimitador(lineas)
    if det:
        filas = list(csv.reader(lineas, delimiter=det[0], skipinitialspace=True))
        return _a_df(filas)
    kv = _clave_valor(lineas)
    if kv is not None:
        return kv
    for pat in (r"\s{2,}", r"\s+"):
        filas = [re.split(pat, l.strip()) for l in lineas]
        cuentas = [len(f) for f in filas]
        moda = max(set(cuentas), key=cuentas.count)
        if moda >= 2 and cuentas.count(moda) / len(lineas) >= 0.8:
            return _a_df(filas)
    return pd.DataFrame({0: [l.strip() for l in lineas]}, dtype=object)


def leer_archivo(nombre: str, contenido: bytes) -> dict[str, pd.DataFrame]:
    """Devuelve {hoja: tabla cruda}. Soporta csv, tsv, txt y xlsx."""
    if nombre.lower().endswith((".xlsx", ".xlsm", ".xls")):
        hojas = pd.read_excel(io.BytesIO(contenido), sheet_name=None, header=None, dtype=object)
        return {k: v for k, v in hojas.items() if not v.dropna(how="all").empty}
    return {"Datos": leer_texto(decodificar(contenido))}


# ------------------------------------------------------------------ conversión
_NUM = re.compile(r"^(?:S/\.?|US\$|\$|€|£)?\s*([-+]?\d[\d.,]*)\s*(%|[A-Za-zµ°/²³]{1,4})?\s*$")


def parse_num(txt: str):
    m = _NUM.match(txt.strip())
    if not m:
        return None
    n, u = m.group(1), m.group(2) or ""
    if "," in n and "." in n:
        dec = "," if n.rfind(",") > n.rfind(".") else "."
        mil = "." if dec == "," else ","
        n = n.replace(mil, "").replace(dec, ".")
    elif "," in n:
        n = n.replace(",", ".") if n.count(",") == 1 else n.replace(",", "")
    elif n.count(".") > 1:
        n = n.replace(".", "")
    try:
        return float(n), u
    except ValueError:
        return None


def _es_numero_py(v) -> bool:
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool)


def _convertir_numerica(s: pd.Series):
    vals = s.dropna()
    if vals.empty:
        return None
    nums, unidades, ok = {}, set(), 0
    for i, v in vals.items():
        if _es_numero_py(v):
            nums[i] = float(v)
            ok += 1
        elif isinstance(v, str):
            p = parse_num(v)
            if p:
                nums[i] = p[0]
                ok += 1
                if p[1]:
                    unidades.add(p[1])
    if ok / len(vals) < 0.9 or len(unidades) > 1:
        return None
    out = pd.Series(nums, dtype=float).reindex(s.index)
    return out, (unidades.pop() if unidades else "")


_FECHA = re.compile(r"^\d{1,4}[/\-.]\d{1,2}[/\-.]\d{1,4}$")


def _convertir_fecha(s: pd.Series):
    vals = s.dropna()
    if vals.empty:
        return None
    if all(isinstance(v, (pd.Timestamp,)) or hasattr(v, "year") and hasattr(v, "month") for v in vals):
        return pd.to_datetime(s, errors="coerce")
    if all(isinstance(v, str) and _FECHA.match(v) for v in vals):
        f = pd.to_datetime(s, dayfirst=True, errors="coerce", format="mixed")
        if f.notna().sum() / len(vals) >= 0.9:
            return f
    return None


def _unificar_categorias(s: pd.Series):
    vals = s.dropna()
    if vals.empty:
        return s, 0
    claves = vals.map(_clave)
    forma = vals.groupby(claves).agg(lambda x: x.value_counts().idxmax())
    nuevo = claves.map(forma)
    cambios = int((nuevo != vals).sum())
    return nuevo.reindex(s.index), cambios


def _nombres_unicos(nombres):
    vistos, out = {}, []
    for n in nombres:
        n = re.sub(r"\s+", " ", str(n)).strip() or "Variable"
        if n in vistos:
            vistos[n] += 1
            n = f"{n}_{vistos[n]}"
        else:
            vistos[n] = 1
        out.append(n)
    return out


def limpiar(raw: pd.DataFrame, encabezado: bool | None = None, quitar_duplicados: bool = False):
    """Organiza una tabla cruda. Devuelve (df, bitácora, unidades)."""
    log = []
    if raw is None or raw.empty:
        return pd.DataFrame(), ["No se encontraron datos."], {}
    df = raw.copy().astype(object)
    df = df.map(lambda v: v.strip() if isinstance(v, str) else v)
    df = df.map(lambda v: np.nan if isinstance(v, str) and v.casefold() in FALTANTES else v)
    f0, c0 = df.shape
    df = df.dropna(how="all").dropna(how="all", axis=1).reset_index(drop=True)
    df.columns = range(df.shape[1])
    if df.shape != (f0, c0):
        log.append(f"Se eliminaron {f0 - df.shape[0]} filas y {c0 - df.shape[1]} columnas completamente vacías.")
    if df.empty:
        return pd.DataFrame(), log + ["No quedaron datos tras la limpieza."], {}

    # fila de inicio (omite títulos sueltos sobre la tabla)
    llenos = df.notna().sum(axis=1)
    ini = int(next(i for i, v in enumerate(llenos) if v >= 0.6 * llenos.max()))
    if ini > 0:
        log.append(f"Se omitieron {ini} fila(s) de título o notas antes de la tabla.")
    df = df.iloc[ini:].reset_index(drop=True)

    primera = df.iloc[0]
    celdas = primera.dropna()
    auto = (len(df) > 1 and len(celdas) >= 0.6 * df.shape[1]
            and all(isinstance(v, str) and parse_num(v) is None for v in celdas)
            and celdas.astype(str).str.casefold().is_unique)
    usar = auto if encabezado is None else encabezado
    if usar:
        nombres = [primera[j] if pd.notna(primera[j]) else f"Variable_{j + 1}" for j in range(df.shape[1])]
        df = df.iloc[1:].reset_index(drop=True)
        log.append("Se detectó la primera fila como encabezado de variables.")
    else:
        nombres = [f"Variable_{j + 1}" for j in range(df.shape[1])]
        log.append("No se detectó encabezado: se asignaron nombres genéricos (Variable_1, Variable_2, ...).")
    df.columns = _nombres_unicos(nombres)

    unidades, resultado = {}, {}
    for c in df.columns:
        s = df[c]
        num = _convertir_numerica(s)
        if num is not None:
            serie, u = num
            perdidos = int(s.notna().sum() - serie.notna().sum())
            if perdidos:
                log.append(f"'{c}': {perdidos} valor(es) no numérico(s) se trataron como faltantes.")
            if u:
                unidades[c] = u
            if serie.dropna().apply(float.is_integer).all():
                serie = serie.astype("Int64")
            resultado[c] = serie
            if any(isinstance(v, str) and ("," in v) for v in s.dropna()):
                log.append(f"'{c}': se interpretó la coma como separador decimal.")
            continue
        fecha = _convertir_fecha(s)
        if fecha is not None:
            resultado[c] = fecha
            log.append(f"'{c}': reconocida como fecha.")
            continue
        s = s.map(lambda v: str(v).strip() if pd.notna(v) else np.nan)
        if s.nunique() <= max(50, 0.5 * len(s)):
            s, cambios = _unificar_categorias(s)
            if cambios:
                log.append(f"'{c}': se unificaron {cambios} categorías escritas de forma distinta (mayúsculas, tildes o espacios).")
        resultado[c] = s
    df = pd.DataFrame(resultado)

    dup = int(df.duplicated().sum())
    if dup:
        if quitar_duplicados:
            df = df.drop_duplicates().reset_index(drop=True)
            log.append(f"Se eliminaron {dup} filas duplicadas.")
        else:
            log.append(f"Hay {dup} filas duplicadas (no se eliminaron).")
    falt = df.isna().sum()
    falt = falt[falt > 0]
    if len(falt):
        log.append("Valores faltantes: " + "; ".join(f"{k} ({v})" for k, v in falt.items()) + ".")
    log.append(f"Resultado: {len(df)} registros y {df.shape[1]} variables.")
    return df, log, unidades


# ------------------------------------------------------------------ clasificación
def orden_ordinal(s: pd.Series):
    """Si los valores pertenecen a una escala ordinal conocida devuelve su orden; si no, None."""
    vals = {_clave(v) for v in s.dropna().unique()}
    if len(vals) < 2:
        return None
    for esc in ESCALAS_ORDINALES:
        if vals <= set(esc):
            orden = [e for e in esc if e in vals]
            originales = {_clave(v): v for v in s.dropna().unique()}
            return [originales[e] for e in orden]
    return None


_ID = re.compile(r"(^|\W)(id|c[oó]digo|codigo|nro|n[°º]|n[uú]mero|dni|nombre|apellido|name|email|correo|tel[eé]fono)(\W|$)", re.I)


def clasificar(df: pd.DataFrame) -> dict[str, str]:
    tipos = {}
    for c in df.columns:
        s = df[c].dropna()
        n = len(s)
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            tipos[c] = "Fecha"
        elif pd.api.types.is_numeric_dtype(df[c]):
            enteros = bool((s % 1 == 0).all()) if n else True
            if enteros and _ID.search(str(c)) and s.nunique() == n:
                tipos[c] = "Texto/Identificador"
            elif enteros and n >= 10 and s.nunique() == n and s.min() in (0, 1) and (np.diff(np.sort(s.astype(float))) == 1).all():
                tipos[c] = "Texto/Identificador"
            else:
                tipos[c] = "Cuantitativa discreta" if enteros else "Cuantitativa continua"
        else:
            nun = s.nunique()
            if _ID.search(str(c)) and nun > 0.5 * n:
                tipos[c] = "Texto/Identificador"
            elif orden_ordinal(s) is not None:
                tipos[c] = "Cualitativa ordinal"
            elif nun == n and n > 10:
                tipos[c] = "Texto/Identificador"
            elif nun <= max(12, 0.5 * n) and nun <= 50:
                tipos[c] = "Cualitativa nominal"
            else:
                tipos[c] = "Texto/Identificador"
    return tipos


def columnas_por_tipo(df: pd.DataFrame, tipos: dict[str, str]):
    cuant = [c for c in df.columns if tipos.get(c, "").startswith("Cuantitativa") and pd.api.types.is_numeric_dtype(df[c])]
    cual = [c for c in df.columns if tipos.get(c, "").startswith("Cualitativa")]
    fechas = [c for c in df.columns if tipos.get(c) == "Fecha" and pd.api.types.is_datetime64_any_dtype(df[c])]
    return cuant, cual, fechas


def categorias(df: pd.DataFrame, col: str, tipos: dict[str, str]):
    """Devuelve (serie de texto, orden de categorías) lista para tablas y gráficos."""
    s = df[col]
    if pd.api.types.is_numeric_dtype(s):
        orden_num = sorted(s.dropna().unique())
        txt = s.map(lambda v: (str(int(v)) if float(v).is_integer() else str(v)) if pd.notna(v) else np.nan)
        orden = [str(int(v)) if float(v).is_integer() else str(v) for v in orden_num]
        return txt, orden
    txt = s.astype(object).where(s.notna(), np.nan)
    if tipos.get(col) == "Cualitativa ordinal":
        o = orden_ordinal(txt)
        if o:
            return txt, o
        return txt, sorted(txt.dropna().unique(), key=str)
    return txt, list(txt.value_counts().index)
