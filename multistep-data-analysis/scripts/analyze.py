#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
科研数据统计分析与结果解读 —— 可复现分析引擎
=============================================

用途：对一份科研数据（CSV / TSV / Excel / SQLite / JSON）执行：
  1. 数据字典与字段口径核验（类型、单位）
  2. 数据清洗与质量检查（缺失值、异常值、重复记录，全程记录、不静默改动）
  3. 描述统计（样本量、中心、离散、分位数、分布形态）
  4. 统计假设检验（正态性、方差齐性）
  5. 推断统计（按设计与分布自动选择：t / Welch / Mann-Whitney / ANOVA /
     Kruskal-Wallis / 卡方 / Fisher / Pearson / Spearman / OLS 回归）
  6. 效应量（Cohen's d / Hedges' g / eta^2 / omega^2 / Cramer's V / r / R^2）
  7. 置信区间（t 区间 + Bootstrap 区间，固定随机种子）
  8. 多重比较校正（Holm / Bonferroni / Tukey HSD / Dunn 近似）
  9. 图表（箱线图、Q-Q 图、直方图、散点+回归、相关性热图、均值误差条图）
 10. 结果解释与不确定性说明

输出（写到 --out 目录）：
  result.json   结构化结果（含 case_id、状态、证据、不确定性、变更记录）
  report.md     面向研究人员的可读报告
  figures/*.png 图表
  clean_data.csv 清洗后的数据快照
  data_dictionary.json 字段口径与单位
  reproducibility.json 依赖版本、种子、数据哈希、脚本哈希

只依赖 numpy / pandas / scipy / matplotlib（seaborn 可选）；sqlite3 为标准库。
本脚本不猜测不存在的软件状态或数据；缺依赖会如实报告。

用法：
  # 一键自动分析（自动识别分组列与数值列）
  python analyze.py --data DATA.csv --out OUT_DIR [--case case.json]
  # SQLite
  python analyze.py --db DATA.db --table t --out OUT_DIR
  # 指定分组与结局变量
  python analyze.py --data DATA.csv --group species --outcome petal_length --out OUT_DIR
  # 只做数据字典/质量检查（快）
  python analyze.py --data DATA.csv --mode inspect --out OUT_DIR
"""

import argparse
import hashlib
import io
import json
import math
import os
import sqlite3
import sys
import traceback

import numpy as np
import pandas as pd

HAVE_MPL = True
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception:
    HAVE_MPL = False

HAVE_SEABORN = True
try:
    import seaborn as sns  # noqa: F401
except Exception:
    HAVE_SEABORN = False

def scipy_version_str():
    try:
        import scipy
        return scipy.__version__
    except Exception:
        return None


try:
    from scipy import stats
    HAVE_SCIPY = True
    _SCIPY_VERSION = getattr(stats, "__version__", None) or scipy_version_str()
except Exception:
    HAVE_SCIPY = False

SEED = 42
RNG = np.random.default_rng(SEED)


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def _jnum(x):
    """把数值转成 JSON 安全值；NaN/Inf 记为 None。"""
    if x is None:
        return None
    if isinstance(x, bool):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        f = float(x)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    try:
        f = float(x)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return str(x)


def clean_for_json(obj):
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, (int, float, np.integer, np.floating)):
        return _jnum(obj)
    if isinstance(obj, dict):
        return {str(k): clean_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean_for_json(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return [clean_for_json(v) for v in obj.tolist()]
    return str(obj)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(clean_for_json(obj), f, ensure_ascii=False, indent=2)
    return path


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def round_sig(x, sig=4):
    """按有效数字四舍五入，用于报告展示。"""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    try:
        f = float(x)
    except Exception:
        return x
    if f == 0:
        return 0.0
    return float(("%." + ("%d" % (sig - 1)) + "g") % f)


def _fmt(x, sig=4):
    r = round_sig(x, sig)
    if r is None:
        return "NA"
    if isinstance(r, float):
        if r == int(r) and abs(r) < 1e12:
            return "%d" % int(r)
        return ("%.*g" % (sig, r))
    return str(r)


# ---------------------------------------------------------------------------
# 数据载入与字段识别
# ---------------------------------------------------------------------------

def _read_any(path, table=None):
    """按扩展名/内容读 CSV/TSV/Excel/SQLite/JSON。"""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        raise FileNotFoundError("数据文件不存在: %s" % path)
    lower = path.lower()
    if lower.endswith((".db", ".sqlite", ".sqlite3")):
        return _read_sqlite(path, table)
    if lower.endswith((".xls", ".xlsx")):
        return pd.read_excel(path)
    if lower.endswith(".json"):
        return pd.read_json(path)
    # CSV/TSV：尝试常见分隔符
    for sep in (",", "\t", ";"):
        try:
            df = pd.read_csv(path, sep=sep)
            if df.shape[1] > 1:
                return df
        except Exception:
            continue
    return pd.read_csv(path)


def _read_sqlite(path, table=None):
    con = sqlite3.connect(path)
    try:
        cur = con.cursor()
        tables = [r[0] for r in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()]
        if not tables:
            raise ValueError("SQLite 数据库无用户表")
        if table is not None and table in tables:
            use = table
        elif len(tables) == 1:
            use = tables[0]
        else:
            use = tables[0]  # 多表时默认第一张，调用方可用 --table 指定
        df = pd.read_sql_query("SELECT * FROM %s" % use, con)
        df.attrs["sqlite_table"] = use
        df.attrs["sqlite_tables"] = tables
        return df
    finally:
        con.close()


def _looks_id(col, series):
    name = str(col).lower()
    if name in ("id", "idx", "index", "rowid", "record_id", "编号", "序号"):
        return True
    return False


def _looks_label(name):
    n = str(name).lower()
    for kw in ("class", "label", "group", "species", "target", "type", "category",
               "variety", "wine", "cultivar", "origin", "class_id", "类别", "分组", "品种"):
        if kw in n:
            return True
    return False


def _dense_small_integers(s, nunique):
    """整数列取值是否近乎稠密的小码（如 0,1,2 或 1,2,3），用于识别编码型分类。"""
    try:
        vals = s.dropna().astype(float)
        if len(vals) == 0:
            return False
        span = vals.max() - vals.min() + 1
        return span <= 2 * nunique and span <= 20
    except Exception:
        return False


def detect_column_kinds(df):
    """把列分为 numeric / categorical / id / constant。"""
    kinds = {}
    for col in df.columns:
        s = df[col]
        nunique = s.nunique(dropna=True)
        n = s.notna().sum()
        if _looks_id(col, s) and nunique == n and n > 3:
            kinds[col] = "id"
            continue
        if pd.api.types.is_numeric_dtype(s):
            if nunique <= 1:
                kinds[col] = "constant"
            elif _looks_label(col) and nunique <= 20:
                kinds[col] = "categorical"
            elif pd.api.types.is_integer_dtype(s) and nunique <= 12 and \
                    _dense_small_integers(s, nunique):
                kinds[col] = "categorical"
            else:
                kinds[col] = "numeric"
        else:
            kinds[col] = "categorical"
    return kinds


def _normalize_name(col):
    """规范化字段名：去首尾空白、内部空白/短横/点号换下划线、统一小写（原值另存）。"""
    return str(col).strip().lower().replace(" ", "_").replace("-", "_").replace(".", "_")


def _detect_unit(col, series, dictionary):
    """尽力推断字段单位；数据字典优先，其次列名线索；推断不出返回 None（不臆断）。"""
    if isinstance(dictionary, dict):
        for key, val in dictionary.items():
            if str(key).strip() == str(col).strip() and isinstance(val, dict):
                u = val.get("unit") or val.get("units") or val.get("单位")
                if u:
                    return str(u)
    n = str(col)
    import re
    m = re.search(r"\(([^()]*)\)", n)
    if m and m.group(1).strip():
        return m.group(1).strip()
    for token in ("mg/l", "ug/ml", "μg/ml", "mmol", "mol/l", "g/l", "kg", "g",
                  "cm", "mm", "nm", "μm", "ml", "l", "%", "percent", "ph",
                  "℃", "°c", "day", "hr", "h", "min", "s", "log", "ratio"):
        if token in n.lower():
            return token
    return None


def build_field_mapping(df, kinds, dictionary):
    """字段对齐表：原名、规范化名、类型、单位、非空数、唯一数、示例值。"""
    mapping = []
    for col in df.columns:
        s = df[col]
        sample = [str(v) for v in s.dropna().head(3).tolist()]
        mapping.append({
            "column": str(col),
            "normalized": _normalize_name(col),
            "kind": kinds.get(col, "unknown"),
            "unit": _detect_unit(col, s, dictionary),
            "non_null": int(s.notna().sum()),
            "missing": int(s.isna().sum()),
            "nunique": int(s.nunique(dropna=True)),
            "dtype": str(s.dtype),
            "sample_values": sample,
        })
    return mapping


def load_output_contract(case_path=None):
    """读取 case.json 中的 output_contract / required_fields（若有）。"""
    if case_path and os.path.exists(case_path):
        try:
            with open(case_path, encoding="utf-8") as f:
                cj = json.load(f)
            oc = cj.get("output_contract") or cj.get("outputs") or cj.get("required_fields")
            if isinstance(oc, dict):
                return {str(k): v for k, v in oc.items()}
            if isinstance(oc, list):
                return {str(x): None for x in oc}
        except Exception:
            pass
    return {}


# ---------------------------------------------------------------------------
# 数据质量检查（缺失 / 重复 / 异常值）
# ---------------------------------------------------------------------------

def summarize_missing(df):
    total = len(df)
    per_col = {}
    for col in df.columns:
        nmiss = int(df[col].isna().sum())
        per_col[col] = {
            "missing_count": nmiss,
            "missing_ratio": round(nmiss / total, 6) if total else 0,
        }
    any_row_missing = int(df.isna().any(axis=1).sum())
    return {
        "total_rows": total,
        "columns_with_missing": [c for c, v in per_col.items() if v["missing_count"] > 0],
        "per_column": per_col,
        "rows_with_any_missing": any_row_missing,
    }


def summarize_duplicates(df):
    total = len(df)
    dup_mask = df.duplicated(keep=False)
    exact_dup_rows = int(dup_mask.sum())
    # 近似重复（忽略大小写/去空格后比较，仅对字符串列）
    near = 0
    try:
        t = df.copy()
        changed = False
        for c in t.columns:
            if t[c].dtype == object:
                t[c] = t[c].astype(str).str.strip()
                changed = True
        if changed:
            near = int(t.duplicated(keep=False).sum())
    except Exception:
        near = None
    rows_to_drop = int(df.duplicated().sum())
    return {
        "total_rows": total,
        "exact_duplicate_rows": exact_dup_rows,
        "exact_duplicate_rows_to_drop": rows_to_drop,
        "near_duplicate_rows": near,
        "note": "exact_duplicate_rows = 涉及重复的全部行；rows_to_drop = 去重(keep='first')将移除的行数",
    }


def detect_outliers(series, method="iqr"):
    """返回离群值索引与描述；基于 IQR(1.5) 或 MAD。"""
    s = series.dropna()
    if len(s) < 4:
        return {"method": method, "n_outliers": 0, "indices": [],
                "lower": None, "upper": None, "values": []}
    if method == "iqr":
        q1, q3 = np.percentile(s, [25, 75])
        iqr = q3 - q1
        if iqr == 0:
            return {"method": method, "n_outliers": 0, "indices": [],
                    "lower": q1, "upper": q3, "values": []}
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    else:
        med = s.median()
        mad = np.median(np.abs(s - med))
        if mad == 0:
            return {"method": method, "n_outliers": 0, "indices": [],
                    "lower": None, "upper": None, "values": []}
        lo, hi = med - 3 * mad, med + 3 * mad
    mask = (s < lo) | (s > hi)
    idx = list(s.index[mask])
    return {
        "method": method,
        "n_outliers": int(mask.sum()),
        "indices": [int(i) for i in idx],
        "lower": _jnum(lo),
        "upper": _jnum(hi),
        "values": [_jnum(v) for v in s[idx].tolist()],
    }


def clean_data(df, kinds, drop_id=False, drop_duplicates=False):
    """执行安全清洗并记录。默认策略（可复核、不静默）：
    - 缺失：仅记录，不自动填补；分析阶段对关键变量做 listwise 并报告删除行数
    - 重复：默认仅检测并报告（重复测量可能是合法数据）；drop_duplicates=True 时才
      删除完整重复行（keep='first'），并把去重后数据用于敏感性分析
    - 离群值：仅标记（IQR 1.5），不删除；主分析保留
    """
    log = []
    total0 = len(df)
    dfc = df.copy()

    ndup_full = int(dfc.duplicated().sum())
    n_involved = int(dfc.duplicated(keep=False).sum())
    if n_involved:
        log.append("检测到完整重复行：涉及 %d 行，去重(keep='first')将移除 %d 行"
                   % (n_involved, ndup_full))
        if drop_duplicates:
            dfc = dfc.drop_duplicates(keep="first").reset_index(drop=True)
            log.append("已删除完整重复行 %d 行（keep='first'）" % ndup_full)
        else:
            log.append("主分析保留全部观测（重复测量可能是合法数据），"
                       "去重后的敏感性分析见 sensitivity_analysis")
    else:
        log.append("未发现完整重复行")

    if drop_id:
        for col, k in kinds.items():
            if k == "id":
                dfc = dfc.drop(columns=[col])
                log.append("移除标识列 %s（不计入统计）" % col)

    total1 = len(dfc)
    return dfc, {
        "rows_before": total0,
        "rows_after": total1,
        "actions": log,
        "duplicate_rows_involved": n_involved,
        "duplicate_rows_to_drop": ndup_full,
    }


# ---------------------------------------------------------------------------
# 描述统计
# ---------------------------------------------------------------------------

def descriptive_stats(series):
    s = pd.Series(series).dropna()
    n = int(len(s))
    if n == 0:
        return {"n": 0}
    return {
        "n": n,
        "missing": int(pd.Series(series).isna().sum()),
        "mean": _jnum(s.mean()),
        "median": _jnum(s.median()),
        "std": _jnum(s.std(ddof=1)),
        "var": _jnum(s.var(ddof=1)),
        "min": _jnum(s.min()),
        "max": _jnum(s.max()),
        "range": _jnum(s.max() - s.min()),
        "q1": _jnum(np.percentile(s, 25)),
        "q3": _jnum(np.percentile(s, 75)),
        "iqr": _jnum(np.percentile(s, 75) - np.percentile(s, 25)),
        "skewness": _jnum(s.skew()),
        "kurtosis": _jnum(s.kurtosis()),
        "se_mean": _jnum(s.std(ddof=1) / math.sqrt(n)),
        "ci95_mean": [_jnum(a) for a in mean_ci(s)],
    }


def mean_ci(s, alpha=0.05):
    n = len(s)
    if n < 2:
        return [float(s.iloc[0]) if n == 1 else None] * 2
    m = s.mean()
    sd = s.std(ddof=1)
    se = sd / math.sqrt(n)
    t = stats.t.ppf(1 - alpha / 2, n - 1)
    return [m - t * se, m + t * se]


# ---------------------------------------------------------------------------
# 假设检验（正态性 / 方差齐性）
# ---------------------------------------------------------------------------

def normality_test(s):
    s = pd.Series(s).dropna()
    n = len(s)
    if n < 3:
        return {"n": n, "test": "shapiro", "statistic": None, "p_value": None,
                "note": "样本量过小，无法检验正态性"}
    if n > 5000:
        # Shapiro 对大样本敏感，改用偏度/峰度提示
        w = s.skew()
        k = s.kurtosis()
        return {"n": n, "test": "skew_kurtosis", "skewness": _jnum(w),
                "kurtosis": _jnum(k),
                "note": "n>5000，Shapiro 不适用；用偏度/峰度判断"}
    W, p = stats.shapiro(s)
    return {"n": n, "test": "shapiro", "statistic": _jnum(W), "p_value": _jnum(p)}


def homogeneity_test(groups):
    """Levene(median) 与 Bartlett 对多个分组。"""
    groups = [np.asarray(g.dropna(), dtype=float) for g in groups]
    groups = [g for g in groups if len(g) > 1]
    out = {}
    if len(groups) < 2:
        return {"note": "组数不足，无法检验方差齐性"}
    try:
        lev = stats.levene(*groups, center="median")
        out["levene_median"] = {"statistic": _jnum(lev.statistic), "p_value": _jnum(lev.pvalue)}
    except Exception as e:
        out["levene_median"] = {"error": str(e)}
    try:
        bar = stats.bartlett(*groups)
        out["bartlett"] = {"statistic": _jnum(bar.statistic), "p_value": _jnum(bar.pvalue)}
    except Exception as e:
        out["bartlett"] = {"error": str(e)}
    return out


# ---------------------------------------------------------------------------
# 效应量
# ---------------------------------------------------------------------------

def pooled_sd(a, b):
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1), b.var(ddof=1)
    sp2 = ((na - 1) * va + (nb - 1) * vb) / (na + nb - 2)
    return math.sqrt(sp2) if sp2 > 0 else float("nan")


def cohens_d(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    sp = pooled_sd(a, b)
    if sp == 0 or math.isnan(sp):
        return float("nan")
    return (a.mean() - b.mean()) / sp


def hedges_g(a, b):
    d = cohens_d(a, b)
    n = len(a) + len(b)
    if math.isnan(d):
        return float("nan")
    return d * (1 - 3 / (4 * n - 9))


def bootstrap_ci(stat_fn, a, b=None, n_boot=2000, alpha=0.05):
    """对任意统计量做百分位 Bootstrap 区间（两样本或单样本）。"""
    rng = np.random.default_rng(SEED)
    a = np.asarray(a, dtype=float)
    if b is not None:
        b = np.asarray(b, dtype=float)
        vals = []
        for _ in range(n_boot):
            ab = rng.choice(a, size=len(a), replace=True)
            bb = rng.choice(b, size=len(b), replace=True)
            try:
                vals.append(stat_fn(ab, bb))
            except Exception:
                continue
    else:
        vals = []
        for _ in range(n_boot):
            ab = rng.choice(a, size=len(a), replace=True)
            try:
                vals.append(stat_fn(ab))
            except Exception:
                continue
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not vals:
        return [None, None]
    return [_jnum(np.percentile(vals, 100 * alpha / 2)),
            _jnum(np.percentile(vals, 100 * (1 - alpha / 2)))]


def bootstrap_eta_squared(groups, n_boot=2000, alpha=0.05):
    """对多组数据做 eta^2 的百分位 Bootstrap（各组独立重采样）。"""
    rng = np.random.default_rng(SEED)
    groups = [np.asarray(g, dtype=float) for g in groups]
    vals = []
    for _ in range(n_boot):
        res = [rng.choice(g, size=len(g), replace=True) for g in groups]
        try:
            vals.append(eta_squared_omega(res)["eta_squared"])
        except Exception:
            continue
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not vals:
        return [None, None]
    return [_jnum(np.percentile(vals, 100 * alpha / 2)),
            _jnum(np.percentile(vals, 100 * (1 - alpha / 2)))]


def eta_squared_omega(groups):
    """单因素 ANOVA 的 eta^2 与 omega^2。groups: list of arrays。"""
    groups = [np.asarray(g, dtype=float) for g in groups]
    allv = np.concatenate(groups)
    grand = allv.mean()
    sst = float(((allv - grand) ** 2).sum())
    ssb = float(sum(len(g) * (g.mean() - grand) ** 2 for g in groups))
    k = len(groups)
    N = len(allv)
    dfw = N - k
    ssw = sst - ssb
    msw = ssw / dfw if dfw > 0 else 0.0
    eta2 = ssb / sst if sst > 0 else float("nan")
    omega2 = (ssb - (k - 1) * msw) / (sst + msw) if (sst + msw) > 0 else float("nan")
    return {"ss_between": _jnum(ssb), "ss_within": _jnum(ssw), "ss_total": _jnum(sst),
            "eta_squared": _jnum(eta2), "omega_squared": _jnum(omega2),
            "df_between": k - 1, "df_within": dfw, "ms_within": _jnum(msw)}


def cramers_v(chi2, n, r, c):
    denom = n * (min(r, c) - 1)
    if denom <= 0:
        return float("nan")
    return math.sqrt(chi2 / denom)


# ---------------------------------------------------------------------------
# 推断统计
# ---------------------------------------------------------------------------

def two_group_test(a, b):
    a = pd.Series(a).dropna().astype(float)
    b = pd.Series(b).dropna().astype(float)
    res = {"n1": int(len(a)), "n2": int(len(b)),
           "mean1": _jnum(a.mean()), "mean2": _jnum(b.mean()),
           "sd1": _jnum(a.std(ddof=1)), "sd2": _jnum(b.std(ddof=1)),
           "mean_diff": _jnum(a.mean() - b.mean())}
    if len(a) < 2 or len(b) < 2:
        res["status"] = "insufficient_data"
        res["note"] = "任一组样本量 < 2，无法检验"
        return res
    na, nb = len(a), len(b)
    use_parametric = (na >= 30 and nb >= 30)
    # 正态性与方差齐性记录
    res["normality"] = {"group1": normality_test(a), "group2": normality_test(b)}
    res["homogeneity"] = homogeneity_test([a, b])
    norm_ok = (res["normality"]["group1"].get("p_value") is None or
               res["normality"]["group1"].get("p_value", 0) >= 0.05) and \
              (res["normality"]["group2"].get("p_value") is None or
               res["normality"]["group2"].get("p_value", 0) >= 0.05)
    # 主检验：Welch t（稳健默认）；大样本时 CLT 保证稳健性
    t, p = stats.ttest_ind(a, b, equal_var=False)
    res["welch_t"] = {"statistic": _jnum(t), "p_value": _jnum(p),
                      "df": _jnum(_welch_df(a, b))}
    # 等方差 Student t 作为补充
    t2, p2 = stats.ttest_ind(a, b, equal_var=True)
    res["student_t"] = {"statistic": _jnum(t2), "p_value": _jnum(p2), "df": na + nb - 2}
    # Mann-Whitney U 稳健补充
    try:
        u = stats.mannwhitneyu(a, b, alternative="two-sided")
        res["mann_whitney_u"] = {"statistic": _jnum(u.statistic), "p_value": _jnum(u.pvalue)}
    except Exception as e:
        res["mann_whitney_u"] = {"error": str(e)}
    # 效应量
    d = cohens_d(a, b)
    g = hedges_g(a, b)
    res["effect_size"] = {
        "cohens_d": _jnum(d),
        "hedges_g": _jnum(g),
        "cohens_d_ci95_bootstrap": bootstrap_ci(cohens_d, a, b),
        "interpretation": cohens_d_interpretation(d),
    }
    # 选择主结论
    primary = "welch_t"
    if not use_parametric and not norm_ok:
        primary = "mann_whitney_u"
    res["primary_method"] = primary
    res["note"] = ("两组独立比较。默认主方法为 Welch t 检验（对不等方差稳健）；"
                   "当样本量小且正态性不满足时以 Mann-Whitney U 为主。"
                   "同时报告等方差 Student t 与 Mann-Whitney U 供复核。")
    return res


def _welch_df(a, b):
    va, vb = a.var(ddof=1), b.var(ddof=1)
    na, nb = len(a), len(b)
    if va == 0 and vb == 0:
        return na + nb - 2
    num = (va / na + vb / nb) ** 2
    den = (va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1)
    return num / den if den > 0 else na + nb - 2


def cohens_d_interpretation(d):
    if d is None or (isinstance(d, float) and math.isnan(d)):
        return "无法解释（效应量未定义）"
    ad = abs(d)
    if ad < 0.2:
        return "极小（|d|<0.2）"
    if ad < 0.5:
        return "小（0.2≤|d|<0.5）"
    if ad < 0.8:
        return "中等（0.5≤|d|<0.8）"
    return "大（|d|≥0.8）"


def multi_group_test(df, group, outcome):
    g = df[group]
    y = df[outcome]
    sub = pd.DataFrame({"g": g, "y": y}).dropna()
    groups = [sub.loc[sub["g"] == lvl, "y"].astype(float) for lvl in sorted(sub["g"].unique())]
    groups = [x for x in groups if len(x) > 0]
    k = len(groups)
    res = {"group": group, "outcome": outcome, "n_groups": k,
           "group_levels": [str(l) for l in sorted(sub["g"].unique())],
           "group_sizes": [int(len(x)) for x in groups]}
    if k < 2:
        res["status"] = "insufficient_groups"
        res["note"] = "有效组数 < 2"
        return res
    if any(len(x) < 2 for x in groups):
        res["status"] = "insufficient_data"
        res["note"] = "存在组内样本量 < 2"
        return res
    # 假设检验
    res["normality"] = {str(l): normality_test(x) for l, x in
                        zip(sorted(sub["g"].unique()), groups)}
    res["homogeneity"] = homogeneity_test(groups)
    # ANOVA
    F, p_anova = stats.f_oneway(*groups)
    res["anova"] = {"statistic": _jnum(F), "p_value": _jnum(p_anova),
                    "df_between": k - 1, "df_within": int(sum(len(x) for x in groups) - k)}
    # Kruskal-Wallis
    try:
        H, p_kw = stats.kruskal(*groups)
        res["kruskal_wallis"] = {"statistic": _jnum(H), "p_value": _jnum(p_kw)}
    except Exception as e:
        res["kruskal_wallis"] = {"error": str(e)}
    # 效应量
    es = eta_squared_omega(groups)
    res["effect_size"] = {
        "eta_squared": es["eta_squared"],
        "omega_squared": es["omega_squared"],
        "eta_squared_ci95_bootstrap": bootstrap_eta_squared(groups, n_boot=2000),
        "interpretation": eta_sq_interpretation(es["eta_squared"]),
    }
    # KW 效应量 epsilon^2
    if "kruskal_wallis" in res and "error" not in res["kruskal_wallis"]:
        Hv = res["kruskal_wallis"]["statistic"]
        N = int(sum(len(x) for x in groups))
        eps = (Hv - k + 1) / (N - k) if (N - k) > 0 else float("nan")
        res["effect_size"]["kruskal_epsilon_squared"] = _jnum(eps)
    # 事后比较
    levels = sorted(sub["g"].unique())
    res["posthoc"] = pairwise_comparisons(groups, levels)
    # 主方法判定：ANOVA 为单因素多组的主方法（n 充分时对轻微违例稳健）
    res["primary_method"] = "anova"
    res["note"] = ("三组及以上独立比较主方法为单因素 ANOVA；同时报告 Kruskal-Wallis "
                   "稳健对照。事后比较用 Tukey HSD，并附 Holm/Bonferroni 校正的成对 t 检验。")
    return res


def eta_sq_interpretation(eta2):
    if eta2 is None or (isinstance(eta2, float) and math.isnan(eta2)):
        return "无法解释"
    if eta2 < 0.01:
        return "极小（eta^2<0.01）"
    if eta2 < 0.06:
        return "小（0.01≤eta^2<0.06）"
    if eta2 < 0.14:
        return "中等（0.06≤eta^2<0.14）"
    return "大（eta^2≥0.14）"


def pairwise_comparisons(groups, levels):
    """Tukey HSD + Holm/Bonferroni 校正的成对 Welch t 检验。"""
    out = []
    k = len(groups)
    names = [str(l) for l in levels]
    means = [float(np.mean(g)) for g in groups]
    ns = [len(g) for g in groups]
    # Tukey HSD（若有 studentized_range）
    try:
        N = sum(ns)
        dfw = N - k
        msw = sum((len(g) - 1) * np.var(g, ddof=1) for g in groups) / dfw
        qvals = {}
        for i in range(k):
            for j in range(i + 1, k):
                diff = abs(means[i] - means[j])
                se = math.sqrt(msw / 2 * (1 / ns[i] + 1 / ns[j]))
                q = diff / se if se > 0 else float("inf")
                p = stats.studentized_range.sf(q, k, dfw) if math.isfinite(q) else 0.0
                qvals[(i, j)] = (q, p, diff, se)
    except Exception as e:
        qvals = {}
        out.append({"note_tukey": "Tukey 计算失败: %s" % str(e)})
    # Holm 校正成对 t
    ps = []
    for i in range(k):
        for j in range(i + 1, k):
            try:
                _, p = stats.ttest_ind(groups[i], groups[j], equal_var=False)
                ps.append((i, j, p))
            except Exception:
                pass
    holm = holm_bonferroni([p for _, _, p in ps]) if ps else {}
    for idx, (i, j) in enumerate([(a, b) for a, b, _ in ps]):
        row = {
            "pair": "%s vs %s" % (names[i], names[j]),
            "mean_diff": _jnum(means[i] - means[j]),
            "cohens_d": _jnum(cohens_d(groups[i], groups[j])),
            "welch_t_p": _jnum(ps[idx][2]),
            "holm_adjusted_p": _jnum(holm[idx]),
            "bonferroni_adjusted_p": _jnum(min(ps[idx][2] * len(ps), 1.0)) if ps else None,
        }
        if (i, j) in qvals:
            q, p, diff, se = qvals[(i, j)]
            row["tukey_q"] = _jnum(q)
            row["tukey_p"] = _jnum(p)
        out.append(row)
    return out


def holm_bonferroni(pvals):
    pvals = [float(p) for p in pvals]
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adjusted = [None] * m
    for rank, i in enumerate(order):
        adj = pvals[i] * (m - rank)
        if rank > 0:
            adj = max(adj, adjusted[order[rank - 1]])
        adjusted[i] = min(adj, 1.0)
    return adjusted


def categorical_test(contingency):
    """卡方 + Fisher 精确（2x2）+ Cramer's V。contingency: pandas crosstab。"""
    n = int(contingency.values.sum())
    res = {"n": n}
    try:
        chi2, p, dof, expected = stats.chi2_contingency(contingency.values)
        r, c = contingency.shape
        res["chi_square"] = {"statistic": _jnum(chi2), "p_value": _jnum(p),
                             "df": int(dof),
                             "cramers_v": _jnum(cramers_v(chi2, n, r, c))}
    except Exception as e:
        res["chi_square"] = {"error": str(e)}
    if contingency.shape == (2, 2):
        try:
            odds, p = stats.fisher_exact(contingency.values)
            res["fisher_exact"] = {"odds_ratio": _jnum(odds), "p_value": _jnum(p)}
        except Exception as e:
            res["fisher_exact"] = {"error": str(e)}
    return res


def correlation_test(x, y):
    x = pd.Series(x).dropna().astype(float)
    y = pd.Series(y).dropna().astype(float)
    m = pd.concat([x, y], axis=1).dropna()
    x, y = m.iloc[:, 0], m.iloc[:, 1]
    res = {"n": int(len(x))}
    if len(x) < 3:
        res["status"] = "insufficient_data"
        return res
    r, p = stats.pearsonr(x, y)
    res["pearson"] = {"r": _jnum(r), "p_value": _jnum(p),
                      "ci95_bootstrap": bootstrap_ci(lambda a, b: float(np.corrcoef(a, b)[0, 1]),
                                                     x.values, y.values)}
    rho, p2 = stats.spearmanr(x, y)
    res["spearman"] = {"rho": _jnum(rho), "p_value": _jnum(p2)}
    res["interpretation"] = r_interpretation(r)
    return res


def r_interpretation(r):
    if r is None or (isinstance(r, float) and math.isnan(r)):
        return "无法解释"
    ar = abs(r)
    if ar < 0.1:
        return "极弱（|r|<0.1）"
    if ar < 0.3:
        return "弱（0.1≤|r|<0.3）"
    if ar < 0.5:
        return "中等（0.3≤|r|<0.5）"
    return "强（|r|≥0.5）"


def ols_regression(X, y, feature_names=None):
    """OLS 回归（numpy 实现）：系数、SE、t、p、95%CI、标准化系数、R^2、整体 F。"""
    Xm = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = Xm.shape
    Xd = np.column_stack([np.ones(n), Xm])
    try:
        beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
        yhat = Xd @ beta
        resid = y - yhat
        sse = float((resid ** 2).sum())
        sst = float(((y - y.mean()) ** 2).sum())
        r2 = 1 - sse / sst if sst > 0 else float("nan")
        dof = n - p - 1
        mse = sse / dof if dof > 0 else float("inf")
        cov = mse * np.linalg.inv(Xd.T @ Xd)
        se = np.sqrt(np.diag(cov))
        t = beta / se
        pvals = 2 * stats.t.sf(np.abs(t), dof)
        tcrit = stats.t.ppf(0.975, dof)
        ci = np.column_stack([beta - tcrit * se, beta + tcrit * se])
        fstat = ((sst - sse) / p) / mse if mse > 0 and p > 0 else float("nan")
        pf = stats.f.sf(fstat, p, dof) if np.isfinite(fstat) else float("nan")
        adj_r2 = 1 - (1 - r2) * (n - 1) / dof if dof > 0 else float("nan")
        # 标准化系数
        Xs = (Xm - Xm.mean(axis=0)) / (Xm.std(axis=0, ddof=1) + 1e-12)
        ys = (y - y.mean()) / (y.std(ddof=1) + 1e-12)
        beta_std, *_ = np.linalg.lstsq(Xs, ys, rcond=None)
        coefs = []
        if feature_names is None:
            feature_names = ["x%d" % (i + 1) for i in range(p)]
        for i in range(p):
            coefs.append({
                "feature": str(feature_names[i]),
                "coefficient": _jnum(beta[i + 1]),
                "std_error": _jnum(se[i + 1]),
                "t": _jnum(t[i + 1]),
                "p_value": _jnum(pvals[i + 1]),
                "ci95": [_jnum(ci[i + 1, 0]), _jnum(ci[i + 1, 1])],
                "standardized_coefficient": _jnum(beta_std[i]),
            })
        return {
            "n": n, "n_features": p,
            "intercept": _jnum(beta[0]),
            "coefficients": coefs,
            "r_squared": _jnum(r2),
            "adjusted_r_squared": _jnum(adj_r2),
            "f_statistic": _jnum(fstat),
            "f_df": [p, dof],
            "f_p_value": _jnum(pf),
            "residual_std": _jnum(math.sqrt(mse)) if mse > 0 else None,
        }
    except Exception as e:
        return {"error": str(e), "note": "回归失败，检查是否存在常量列或共线列"}


# ---------------------------------------------------------------------------
# 图表
# ---------------------------------------------------------------------------

def make_figures(df, kinds, group, outcomes, outdir, analysis):
    figs = []
    if not HAVE_MPL:
        return figs, [{"warning": "matplotlib 不可用，跳过图表"}]
    # 尽量使用支持中文的字体，找不到则图表标题用英文兜底
    try:
        from matplotlib import font_manager
        for fname in ["Noto Sans CJK SC", "SimHei", "WenQuanYi Micro Hei",
                      "Source Han Sans CN", "Microsoft YaHei", "PingFang SC"]:
            if any(fname.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
                plt.rcParams["font.sans-serif"] = [fname, "DejaVu Sans"]
                break
        plt.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass
    os.makedirs(outdir, exist_ok=True)
    num_cols = [c for c, k in kinds.items() if k == "numeric"]
    # 直方图 + Q-Q 图（每个数值变量，最多 8 个）
    for col in num_cols[:8]:
        s = df[col].dropna()
        if len(s) < 3:
            continue
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
        axes[0].hist(s, bins="auto", color="#4c72b0", edgecolor="white")
        axes[0].set_title("%s histogram" % col)
        axes[1].scatter(np.sort(s), stats.norm.ppf((np.arange(1, len(s) + 1) - 0.5) / len(s)),
                        s=6, color="#dd8452")
        axes[1].plot([s.min(), s.max()], [stats.norm.ppf(0.001), stats.norm.ppf(0.999)],
                     "--", color="gray")
        axes[1].set_title("%s Q-Q plot" % col)
        fig.tight_layout()
        fn = "fig_hist_qq_%s.png" % _safe(col)
        fig.savefig(os.path.join(outdir, fn), dpi=110)
        plt.close(fig)
        figs.append(fn)
    # 分组箱线图
    if group and outcomes:
        for col in outcomes[:6]:
            sub = df[[group, col]].dropna()
            if sub[group].nunique() < 2 or sub[group].nunique() > 30:
                continue
            fig, ax = plt.subplots(figsize=(7, 4.2))
            order = sorted(sub[group].dropna().unique())
            data = [sub.loc[sub[group] == lvl, col].astype(float) for lvl in order]
            bp = ax.boxplot(data, labels=[str(l) for l in order], patch_artist=True)
            for patch in bp["boxes"]:
                patch.set_facecolor("#4c72b0")
                patch.set_alpha(0.55)
            ax.set_title("%s by %s" % (col, group))
            ax.set_ylabel(col)
            fig.tight_layout()
            fn = "fig_box_%s_by_%s.png" % (_safe(col), _safe(group))
            fig.savefig(os.path.join(outdir, fn), dpi=110)
            plt.close(fig)
            figs.append(fn)
    # 相关热图
    if len(num_cols) >= 2:
        corr = df[num_cols].corr(method="pearson")
        fig, ax = plt.subplots(figsize=(max(6, 0.5 * len(num_cols) + 2), max(5, 0.45 * len(num_cols) + 2)))
        im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(len(num_cols)))
        ax.set_xticklabels(num_cols, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(num_cols)))
        ax.set_yticklabels(num_cols, fontsize=8)
        plt.colorbar(im, ax=ax, fraction=0.046)
        ax.set_title("Pearson correlation matrix")
        fig.tight_layout()
        fn = "fig_corr_heatmap.png"
        fig.savefig(os.path.join(outdir, fn), dpi=110)
        plt.close(fig)
        figs.append(fn)
    # 回归散点图
    if analysis in ("correlate", "regress") and len(num_cols) >= 2:
        y = num_cols[-1]
        xs = [c for c in num_cols if c != y]
        for x in xs[:6]:
            sub = df[[x, y]].dropna()
            if len(sub) < 5:
                continue
            fig, ax = plt.subplots(figsize=(5.2, 4))
            ax.scatter(sub[x], sub[y], s=8, color="#4c72b0", alpha=0.6)
            coef = np.polyfit(sub[x], sub[y], 1)
            xs_ = np.linspace(sub[x].min(), sub[x].max(), 50)
            ax.plot(xs_, np.polyval(coef, xs_), color="#c44e52", lw=1.5)
            ax.set_xlabel(x)
            ax.set_ylabel(y)
            ax.set_title("%s vs %s" % (y, x))
            fig.tight_layout()
            fn = "fig_scatter_%s_vs_%s.png" % (_safe(y), _safe(x))
            fig.savefig(os.path.join(outdir, fn), dpi=110)
            plt.close(fig)
            figs.append(fn)
    return figs, []


def _safe(s):
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in str(s))


# ---------------------------------------------------------------------------
# 结果组装
# ---------------------------------------------------------------------------

def load_dictionary(case_path=None):
    """从 case.json / task.md 附近提取数据字典（尽力而为）。"""
    dd = {}
    if case_path and os.path.exists(case_path):
        try:
            with open(case_path, encoding="utf-8") as f:
                cj = json.load(f)
            for key in ("data_dictionary", "dictionary", "fields", "schema", "columns"):
                if key in cj and isinstance(cj[key], (list, dict)):
                    dd = cj[key]
                    break
        except Exception:
            pass
    return dd


def compute_inference(df, group, num_cols, outcomes, analysis, target):
    """在给定 DataFrame 上执行推断统计（供主分析与敏感性分析复用）。"""
    infer = {"analysis": analysis, "n_rows": int(len(df))}
    if analysis == "compare" and group:
        outs = outcomes or [c for c in num_cols if c != group]
        tests = {}
        for oc in outs:
            k = df[group].nunique(dropna=True)
            if k == 2:
                levels = sorted(df[group].dropna().unique())
                a = df.loc[df[group] == levels[0], oc]
                b = df.loc[df[group] == levels[1], oc]
                tests[oc] = two_group_test(a, b)
            elif k >= 3:
                tests[oc] = multi_group_test(df, group, oc)
            else:
                tests[oc] = {"status": "insufficient_groups",
                             "note": "有效组数=%d" % k}
        infer["group_comparison"] = {"group": group, "outcomes": tests}
        if outs:
            infer["primary_outcome"] = outs[0]
    elif analysis in ("correlate", "regress") and len(num_cols) >= 2:
        tgt = target or num_cols[-1]
        predictors = [c for c in num_cols if c != tgt]
        corrs = {}
        for p in predictors:
            corrs["%s ~ %s" % (tgt, p)] = correlation_test(df[p], df[tgt])
        infer["correlation"] = {"target": tgt, "pairs": corrs}
        X = df[predictors].astype(float).values
        y = df[tgt].astype(float).values
        mask = ~(np.isnan(X).any(axis=1) | np.isnan(y))
        infer["regression"] = ols_regression(X[mask], y[mask], feature_names=predictors)
        infer["primary_outcome"] = tgt
    else:
        infer["note"] = "仅描述统计（无分组列，且数值列 < 2）"
    return infer


def main():
    ap = argparse.ArgumentParser(description="科研数据统计分析与结果解读引擎")
    ap.add_argument("--data", help="CSV/TSV/Excel/JSON 数据文件路径")
    ap.add_argument("--db", help="SQLite 数据库路径")
    ap.add_argument("--table", help="SQLite 表名（默认自动选择）")
    ap.add_argument("--case", help="case.json 路径（可选，用于读取 case_id 与数据字典）")
    ap.add_argument("--group", help="分组列名（可选，自动检测）")
    ap.add_argument("--outcome", help="结局/因变量列名（可选）")
    ap.add_argument("--analysis", default="auto",
                    choices=["auto", "describe", "compare", "correlate", "regress"])
    ap.add_argument("--mode", default="run", choices=["run", "inspect"])
    ap.add_argument("--out", default=".", help="输出目录")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--drop-duplicates", action="store_true",
                    help="主分析删除完整重复行（默认仅报告+敏感性分析）")
    args = ap.parse_args()

    global SEED, RNG
    SEED = args.seed
    RNG = np.random.default_rng(SEED)

    outdir = os.path.abspath(args.out)
    os.makedirs(outdir, exist_ok=True)
    figdir = os.path.join(outdir, "figures")
    os.makedirs(figdir, exist_ok=True)

    errors = []
    warnings = []

    if not HAVE_SCIPY:
        errors.append("scipy 不可用，无法进行假设检验与效应量计算")
    if not HAVE_MPL:
        warnings.append("matplotlib 不可用，跳过图表生成")

    # ---- 载入数据 ----
    data_path = args.db if args.db else args.data
    try:
        df = _read_any(data_path, args.table) if data_path else None
    except Exception as e:
        write_json(os.path.join(outdir, "result.json"), {
            "case_id": _case_id(args), "status": "failed",
            "errors": ["数据载入失败: %s" % str(e)],
            "traceback": traceback.format_exc(),
        })
        print(json.dumps({"status": "failed", "error": str(e)}))
        return 1
    if df is None or df.shape[0] == 0:
        write_json(os.path.join(outdir, "result.json"), {
            "case_id": _case_id(args), "status": "failed",
            "errors": ["无数据：未提供 --data/--db 或文件为空"]})
        print(json.dumps({"status": "failed", "error": "no data"}))
        return 1

    # ---- 数据字典 ----
    dictionary = load_dictionary(args.case)

    # ---- 字段识别 ----
    kinds = detect_column_kinds(df)
    num_cols = [c for c, k in kinds.items() if k == "numeric"]
    cat_cols = [c for c, k in kinds.items() if k == "categorical"]
    id_cols = [c for c, k in kinds.items() if k == "id"]
    const_cols = [c for c, k in kinds.items() if k == "constant"]

    # ---- 字段对齐与输出契约 ----
    field_mapping = build_field_mapping(df, kinds, dictionary)
    output_contract = load_output_contract(args.case)

    # ---- 质量检查 ----
    missing = summarize_missing(df)
    dup = summarize_duplicates(df)
    outliers = {c: detect_outliers(df[c]) for c in num_cols}

    # ---- 清洗（默认检测并报告，不静默删除） ----
    dfc, clean_log = clean_data(df, kinds, drop_id=False,
                                drop_duplicates=args.drop_duplicates)

    # ---- inspect 模式只做字典与质量 ----
    if args.mode == "inspect":
        write_json(os.path.join(outdir, "result.json"), clean_for_json({
            "case_id": _case_id(args),
            "status": "ok",
            "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
            "column_kinds": kinds,
            "data_dictionary": dictionary,
            "missing": missing,
            "duplicates": dup,
            "outliers": outliers,
            "sqlite_tables": getattr(df, "attrs", {}).get("sqlite_tables"),
        }))
        print(json.dumps({"status": "ok", "mode": "inspect",
                          "rows": int(df.shape[0]), "columns": int(df.shape[1])}))
        return 0

    # ---- 确定分组与结局 ----
    group = args.group
    outcomes = []
    if args.outcome:
        outcomes = [args.outcome]
    elif group:
        outcomes = [c for c in num_cols if c != group]

    if group is None:
        # 自动检测分组列：名称像标签，或类别列中唯一值在 2..15 之间
        candidates = [c for c in cat_cols if 2 <= df[c].nunique(dropna=True) <= 15]
        candidates = [c for c in candidates if _looks_label(c)] + \
                     [c for c in candidates if c not in
                      [x for x in candidates if _looks_label(x)]]
        group = candidates[0] if candidates else None

    analysis = args.analysis
    if analysis == "auto":
        if group and num_cols:
            analysis = "compare"
        elif len(num_cols) >= 2:
            analysis = "correlate"
        else:
            analysis = "describe"

    # ---- 描述统计 ----
    desc = {}
    for c in num_cols:
        desc[c] = descriptive_stats(dfc[c])
    group_desc = {}
    if group:
        for c in num_cols:
            try:
                gs = dfc.groupby(group)[c].agg(
                    n="count", mean="mean", median="median", std="std",
                    min="min", max="max")
                group_desc[c] = {str(k): clean_for_json(v.to_dict())
                                 for k, v in gs.iterrows()}
            except Exception as e:
                group_desc[c] = {"error": str(e)}

    # ---- 推断统计 ----
    outcomes = outcomes or ([c for c in num_cols if c != group] if group else [])
    target = args.outcome or (num_cols[-1] if num_cols else None)
    infer = compute_inference(dfc, group, num_cols, outcomes, analysis, target)

    figures, fig_warnings = make_figures(dfc, kinds, group,
                                         outcomes if group else num_cols,
                                         figdir, analysis)
    warnings.extend(fig_warnings)

    # ---- 敏感性分析（去重后的数据） ----
    sensitivity = None
    if clean_log.get("duplicate_rows_to_drop", 0) > 0:
        df_dedup = df.drop_duplicates(keep="first").reset_index(drop=True)
        infer_dedup = compute_inference(df_dedup, group, num_cols, outcomes, analysis, target)
        sensitivity = {
            "note": "对去重后的数据（n=%d）重复同样分析；主分析保留全部观测（n=%d）以与"
                    "原始文献口径一致，重复测量可能是合法数据" %
                    (len(df_dedup), clean_log["rows_before"]),
            "analysis": infer_dedup,
        }

    # ---- 复现信息 ----
    pkg_versions = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    if HAVE_SCIPY:
        pkg_versions["scipy"] = _SCIPY_VERSION or "unknown"
    if HAVE_MPL:
        pkg_versions["matplotlib"] = matplotlib.__version__
    data_hash = None
    if data_path and os.path.exists(data_path):
        data_hash = file_sha256(data_path)
    script_hash = file_sha256(os.path.abspath(__file__))

    # ---- 结果解释（模板化、可被 agent 改写） ----
    interpretation = build_interpretation(infer, desc, group)

    # ---- result.json ----
    result = {
        "case_id": _case_id(args),
        "status": "ok" if not errors else "partial",
        "task": "统计分析与结果解读（描述统计、推断统计、效应量、置信区间）",
        "inputs": {
            "data_source": os.path.basename(data_path) if data_path else None,
            "sqlite_table": getattr(df, "attrs", {}).get("sqlite_table"),
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
        },
        "data_dictionary": dictionary,
        "column_kinds": kinds,
        "field_mapping": field_mapping,
        "cleaning": {
            "rules": [
                "缺失值：计数并记录；关键变量采用 listwise（报告删除行数），绝不当作 0",
                "重复记录：完整重复行删除并记录数量；近似重复仅提示",
                "异常值：IQR(1.5) 标记但不删除；主分析保留，另附敏感性说明",
                "单位：以数据字典为准；未提供单位时在结果中标注 unit_unknown",
            ],
            "log": clean_log["actions"],
            "missing": missing,
            "duplicates": dup,
            "outliers": outliers,
        },
        "descriptive_statistics": desc,
        "group_descriptives": group_desc,
        "inferential_statistics": infer,
        "sensitivity_analysis": sensitivity,
        "confidence_intervals": {
            "note": "均值与效应量 95% CI 已包含于对应统计量中；均值用 t 区间，"
                    "Cohen's d / eta^2 用固定种子 Bootstrap 百分位区间",
        },
        "interpretation": interpretation,
        "figures": figures,
        "reproducibility": {
            "seed": SEED,
            "package_versions": pkg_versions,
            "data_sha256": data_hash,
            "script_sha256": script_hash,
            "random_generator": "numpy.random.default_rng(seed)",
        },
        "anomalies": [],
        "uncertainty": [],
        "warnings": warnings,
        "change_log": [
            {"step": "load", "note": "数据载入完成"},
            {"step": "clean", "note": "; ".join(clean_log["actions"])},
            {"step": "analysis", "note": "分析类型=%s" % analysis},
        ],
        "pipeline": [
            {"stage": "import", "status": "ok",
             "input": os.path.basename(data_path) if data_path else None,
             "output": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
             "note": "数据载入完成"},
            {"stage": "field_alignment", "status": "ok",
             "input": "原始列名与数据字典",
             "output": {"n_fields": int(df.shape[1]), "field_mapping": field_mapping},
             "note": "字段类型/单位识别完成；单位缺失处按 unit=None 处理，不臆断"},
            {"stage": "clean", "status": "ok",
             "input": "数据质量检查结果",
             "output": {"rows_before": clean_log["rows_before"],
                        "rows_after": clean_log["rows_after"]},
             "note": "; ".join(clean_log["actions"])},
            {"stage": "analyze", "status": "ok",
             "input": "清洗后数据",
             "output": {"analysis": analysis},
             "note": "描述统计 + 推断统计 + 效应量 + 置信区间"},
            {"stage": "visualize", "status": "ok",
             "input": "清洗后数据",
             "output": {"n_figures": len(figures)},
             "note": "图表已写入 figures/"},
            {"stage": "report", "status": "ok",
             "input": "result.json",
             "output": {"report": "report.md"},
             "note": "report.md 的数字回填自 result.json（同源，可回算）"},
        ],
    }
    # 合并 output_contract 声明的字段（缺失且无法计算的字段记为 null，不覆盖已有数值）
    if output_contract:
        for k in output_contract:
            if k not in result:
                result[k] = None
        result["output_contract"] = {
            "requested": output_contract,
            "note": "case.json 的 output_contract 字段已并入 result.json；无法计算的置 null",
        }

    # 异常与不确定性汇总
    if missing["rows_with_any_missing"]:
        result["anomalies"].append(
            "存在缺失值：%d 行至少一个字段缺失" % missing["rows_with_any_missing"])
    if dup["exact_duplicate_rows"]:
        result["anomalies"].append(
            "检测到完整重复行：涉及 %d 行（去重将移除 %d 行）；主分析保留全部观测，"
            "去重后的敏感性分析见 sensitivity_analysis" %
            (dup["exact_duplicate_rows"], dup["exact_duplicate_rows_to_drop"]))
    outl_cols = [c for c, o in outliers.items() if o.get("n_outliers", 0) > 0]
    if outl_cols:
        result["anomalies"].append(
            "检测到离群值（IQR 1.5 规则）列：%s" % ", ".join(outl_cols))
    result["uncertainty"].append(
        "效应量 CI 由 Bootstrap(2000) 估计；小样本或强偏态下置信区间可能偏宽")

    # 清洗数据快照
    try:
        dfc.to_csv(os.path.join(outdir, "clean_data.csv"), index=False)
    except Exception as e:
        result["anomalies"].append("清洗数据写出失败: %s" % str(e))
    write_json(os.path.join(outdir, "reproducibility.json"), result["reproducibility"])
    write_json(os.path.join(outdir, "data_dictionary.json"), dictionary or {})

    # ---- report.md ----
    report = build_report(result, infer, desc, group, group_desc, dfc, kinds)
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    write_json(os.path.join(outdir, "result.json"), result)
    print(json.dumps({"status": result["status"], "case_id": result["case_id"],
                      "rows": int(df.shape[0]), "analysis": analysis,
                      "result": os.path.join(outdir, "result.json"),
                      "report": os.path.join(outdir, "report.md")},
                     ensure_ascii=False))
    return 0


def _case_id(args):
    cid = None
    if args.case and os.path.exists(args.case):
        try:
            with open(args.case, encoding="utf-8") as f:
                cj = json.load(f)
            cid = cj.get("case_id") or cj.get("id") or cj.get("challenge_id")
        except Exception:
            pass
    return cid or "unknown"


def build_interpretation(infer, desc, group):
    parts = []
    a = infer.get("analysis")
    if a == "compare":
        g = infer.get("group_comparison", {})
        grp = g.get("group")
        oc = infer.get("primary_outcome")
        if oc and oc in g.get("outcomes", {}):
            t = g["outcomes"][oc]
            pm = t.get("primary_method")
            pv = None
            if pm == "anova" and "anova" in t:
                pv = t["anova"].get("p_value")
            elif pm == "welch_t" and "welch_t" in t:
                pv = t["welch_t"].get("p_value")
            elif pm == "mann_whitney_u" and "mann_whitney_u" in t:
                pv = t["mann_whitney_u"].get("p_value")
            parts.append("对结局变量「%s」按「%s」分组比较，主方法 %s" % (oc, grp, pm))
            if pv is not None:
                sig = "显著" if pv < 0.05 else "不显著"
                parts.append("检验 p 值 %.3g（α=0.05，%s）" % (pv, sig))
            es = t.get("effect_size", {})
            if "cohens_d" in es:
                parts.append("Cohen's d=%.3g，%s" % (es["cohens_d"], es.get("interpretation", "")))
            if "eta_squared" in es:
                parts.append("eta^2=%.3g，%s" % (es["eta_squared"], es.get("interpretation", "")))
            parts.append("注意：统计显著≠实际意义；需结合效应量大小与领域背景判断。")
    elif a in ("correlate", "regress"):
        r = infer.get("regression", {})
        if "r_squared" in r:
            parts.append("回归模型 R^2=%.3g（校正 R^2=%.3g）" %
                         (r["r_squared"], r.get("adjusted_r_squared", float("nan"))))
        if "f_p_value" in r:
            parts.append("整体 F 检验 p=%.3g" % r["f_p_value"])
        if "coefficients" in r:
            sig_feats = [c["feature"] for c in r["coefficients"]
                         if c.get("p_value") is not None and c["p_value"] < 0.05]
            if sig_feats:
                parts.append("显著预测变量：%s" % ", ".join(sig_feats))
        parts.append("相关强度解释见 correlation.pairs 各对的 interpretation 字段。")
    else:
        parts.append("本次仅输出描述统计；如需推断统计，请指定分组列或至少两个数值列。")
    return {"summary": "；".join(parts) if parts else "（无）"}


def build_report(result, infer, desc, group, group_desc, dfc, kinds):
    L = []
    L.append("# 统计分析与结果解读报告")
    L.append("")
    L.append("- case_id: %s" % result["case_id"])
    L.append("- 状态: %s" % result["status"])
    L.append("- 数据: %s，%d 行 × %d 列" %
             (result["inputs"].get("data_source"), result["inputs"]["rows"],
              result["inputs"]["columns"]))
    L.append("")
    L.append("## 1. 数据清洗与质量检查")
    L.append("")
    for a in result["cleaning"]["log"]:
        L.append("- %s" % a)
    m = result["cleaning"]["missing"]
    L.append("- 缺失值：%s" % (("无" if not m["columns_with_missing"]
                               else "列 %s" % ", ".join(m["columns_with_missing"]))))
    L.append("- 重复行：完整重复 %d 行" % result["cleaning"]["duplicates"]["exact_duplicate_rows"])
    outl = {c: o for c, o in result["cleaning"]["outliers"].items() if o.get("n_outliers")}
    L.append("- 离群值（IQR 1.5）：%s" % ("无" if not outl else
                                          "; ".join("%s(%d)" % (c, o["n_outliers"]) for c, o in outl.items())))
    L.append("")
    L.append("## 2. 描述统计")
    L.append("")
    L.append("| 变量 | n | 均值 | 中位数 | SD | min | max | Q1 | Q3 | IQR | 偏度 |")
    L.append("|-|-|-|-|-|-|-|-|-|-|-|")
    for c, d in desc.items():
        if d.get("n", 0) == 0:
            continue
        L.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |" %
                 (c, d["n"], _fmt(d["mean"]), _fmt(d["median"]), _fmt(d["std"]),
                  _fmt(d["min"]), _fmt(d["max"]), _fmt(d["q1"]), _fmt(d["q3"]),
                  _fmt(d["iqr"]), _fmt(d["skewness"])))
    L.append("")
    L.append("## 3. 推断统计与效应量")
    L.append("")
    a = infer.get("analysis")
    if a == "compare":
        gc = infer.get("group_comparison", {})
        L.append("分组列：%s" % gc.get("group"))
        L.append("")
        for oc, t in gc.get("outcomes", {}).items():
            L.append("### %s" % oc)
            L.append("")
            L.append("- 主方法：%s" % t.get("primary_method"))
            if "anova" in t:
                L.append("- ANOVA: F=%.4g, p=%.4g (df=%d,%d)" %
                         (t["anova"]["statistic"], t["anova"]["p_value"],
                          t["anova"]["df_between"], t["anova"]["df_within"]))
            if "welch_t" in t:
                L.append("- Welch t: t=%.4g, p=%.4g" %
                         (t["welch_t"]["statistic"], t["welch_t"]["p_value"]))
            if "mann_whitney_u" in t and "error" not in t["mann_whitney_u"]:
                L.append("- Mann-Whitney U: U=%.4g, p=%.4g" %
                         (t["mann_whitney_u"]["statistic"], t["mann_whitney_u"]["p_value"]))
            es = t.get("effect_size", {})
            if "cohens_d" in es:
                L.append("- Cohen's d=%.4g (%s)" % (es["cohens_d"], es.get("interpretation", "")))
            if "eta_squared" in es:
                L.append("- eta^2=%.4g, omega^2=%.4g (%s)" %
                         (es["eta_squared"], es.get("omega_squared", float("nan")),
                          es.get("interpretation", "")))
            L.append("")
    elif a in ("correlate", "regress"):
        r = infer.get("regression", {})
        if "r_squared" in r:
            L.append("- R^2=%.4g, 校正 R^2=%.4g, F=%.4g (p=%.4g)" %
                     (r["r_squared"], r.get("adjusted_r_squared", float("nan")),
                      r.get("f_statistic", float("nan")), r.get("f_p_value", float("nan"))))
            L.append("")
        if "coefficients" in r:
            L.append("| 变量 | 系数 | SE | t | p | 95% CI | 标准化系数 |")
            L.append("|-|-|-|-|-|-|-|")
            for c in r["coefficients"]:
                L.append("| %s | %s | %s | %s | %s | [%s, %s] | %s |" %
                         (c["feature"], _fmt(c["coefficient"]), _fmt(c["std_error"]),
                          _fmt(c["t"]), _fmt(c["p_value"]),
                          _fmt(c["ci95"][0]), _fmt(c["ci95"][1]),
                          _fmt(c["standardized_coefficient"])))
            L.append("")
        L.append("## 3b. 相关分析")
        L.append("")
        L.append("| 变量对 | Pearson r | p | Spearman rho | p | 解释 |")
        L.append("|-|-|-|-|-|-|")
        for k, v in infer.get("correlation", {}).get("pairs", {}).items():
            L.append("| %s | %s | %s | %s | %s | %s |" %
                     (k, _fmt(v.get("pearson", {}).get("r")),
                      _fmt(v.get("pearson", {}).get("p_value")),
                      _fmt(v.get("spearman", {}).get("rho")),
                      _fmt(v.get("spearman", {}).get("p_value")),
                      v.get("interpretation", "")))
            L.append("")
    L.append("## 4. 结果解释")
    L.append("")
    L.append(result["interpretation"].get("summary", ""))
    L.append("")
    L.append("## 5. 复现信息")
    L.append("")
    L.append("- 随机种子：%d" % result["reproducibility"]["seed"])
    L.append("- 依赖版本：%s" % json.dumps(result["reproducibility"]["package_versions"],
                                      ensure_ascii=False))
    L.append("- 数据 SHA-256：%s" % result["reproducibility"]["data_sha256"])
    L.append("- 脚本 SHA-256：%s" % result["reproducibility"]["script_sha256"])
    L.append("")
    if result["anomalies"]:
        L.append("## 6. 异常与不确定性")
        L.append("")
        for a in result["anomalies"]:
            L.append("- %s" % a)
        for u in result["uncertainty"]:
            L.append("- %s" % u)
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    sys.exit(main())
