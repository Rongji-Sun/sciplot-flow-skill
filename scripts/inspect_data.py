#!/usr/bin/env python3
"""
Deterministic, token-saving multi-omics & clinical data inspector for sciplot-flow-skill v1.0.0.
Eliminates LLM boilerplate data-reading scripts across:
  1. Standard experimental / epidemiological / toxicology tables (.xlsx / .csv / .tsv)
  2. Transcriptomics & Single-Cell: Bulk RNA-seq DEG, GO/KEGG/GSEA enrichment, large expression
     matrices, .h5ad (zero-RAM HDF5 via h5py), and .rds (dispatched to standalone scripts/inspect_rds.R
     with native Seurat v5 Assay5/Layers/JoinLayers inspection)
  3. Metabolomics & Lipidomics: VIP/FC/p diff tables & intensity matrices (QC column + 80%-rule detection)
  4. Proteomics & PTMomics: REV__/CON__ reverse-decoy & contaminant screening + missingness audit
  5. Microbiome & Metagenomics: OTU/ASV/Taxa sparsity & relative-abundance vs counts detection
  6. Clinical Survival (KM/Cox), Regression Forest Plot (HR/OR + 95% CI), and ML Evaluation tables
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:
    from scipy import stats as sp_stats
except Exception:
    sp_stats = None

SCRIPT_DIR = Path(os.path.abspath(os.path.dirname(__file__)))
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
FOOTER_KEYWORDS = (
    "平均", "均值", "合计", "总计", "小计", "标准差", "注：", "注:", "备注",
    "mean", "average", "total", "sum", "std", "sd", "sem", "note:", "notes:"
)

FAST_HASH_THRESHOLD_BYTES = 200 * 1024 * 1024
LARGE_TABLE_BYTES = 15 * 1024 * 1024
LARGE_ROW_THRESHOLD = 5000
LARGE_COL_THRESHOLD = 60

# Column-name alias dictionaries for deterministic multi-omics / clinical / ML detection
DEG_LFC_ALIASES = {"log2foldchange", "logfc", "avg_log2fc", "log2fc", "lfc", "foldchange_log2"}
DEG_PADJ_ALIASES = {"padj", "fdr", "p_val_adj", "adj.p.val", "qvalue", "q_value", "bh_p", "p.adjust"}
DEG_PVAL_ALIASES = {"pvalue", "p_val", "p.value", "pval", "p_value", "p"}
ENRICH_TERM_ALIASES = {"description", "term", "pathway", "pathway_name", "go_term", "kegg_pathway"}
ENRICH_STAT_ALIASES = {"p.adjust", "padj", "fdr", "qvalue", "nes", "generatio", "richfactor", "count", "impact", "pathway_impact"}

METAB_VIP_ALIASES = {"vip", "vip_score", "oplsda_vip", "plsda_vip"}
METAB_FC_ALIASES = {"fc", "fold_change", "foldchange", "ratio"}
METAB_MZ_ALIASES = {"m/z", "mz", "m.z", "mass_to_charge", "precursor_mz", "precursormz"}
METAB_RT_ALIASES = {"rt", "rt_min", "retention_time", "rt(min)", "rt_sec"}
METAB_ID_ALIASES = {"metabolite", "compound", "compound_name", "lipid", "superclass", "hmdb", "kegg_id"}
QC_COL_RE = re.compile(r"(^|[_\-\s])qc([_\-\s]?\d*|$)", re.IGNORECASE)

PROT_ID_ALIASES = {
    "accession", "uniprot", "uniprot_id", "protein", "protein_id", "protein.ids",
    "majority.protein.ids", "majority protein ids", "protein_groups", "gene.names",
    "peptides", "unique_peptides", "phospho_site", "ptm_site", "modification", "site_position"
}
PROT_QUANT_RE = re.compile(r"(lfq|ibaq|tmt|itraq|dia|intensity)", re.IGNORECASE)
PROT_DECOY_RE = re.compile(r"(^|;|\s)(REV__|CON__|REVERSE_|CONTAMINANT_)", re.IGNORECASE)

MICRO_COL_ALIASES = {
    "otu", "otu_id", "asv", "asv_id", "taxon", "taxa", "taxonomy", "species", "genus",
    "family", "order", "class", "phylum", "kingdom", "domain", "clade_name"
}
MICRO_PREFIX_RE = re.compile(r"(?:^|;|\|)\s*[dkpcofgs]__", re.IGNORECASE)

SURV_TIME_ALIASES = {"os_time", "pfs_time", "dfs_time", "rfs_time", "survival_time", "time", "futime", "follow_up", "followup_time", "months", "days"}
SURV_EVENT_ALIASES = {"os_status", "pfs_status", "dfs_status", "rfs_status", "status", "event", "fustat", "vital_status", "death", "censor"}

FOREST_EFFECT_ALIASES = {"hr", "or", "rr", "hazard_ratio", "odds_ratio", "risk_ratio", "beta", "estimate", "log_hr", "log_or"}
FOREST_LOW_ALIASES = {"ci_low", "ci_lower", "lower_95", "lower95", "lci", "ci_l", "lower", "conf.low", "hr_low", "or_low"}
FOREST_HIGH_ALIASES = {"ci_high", "ci_upper", "upper_95", "upper95", "uci", "ci_u", "upper", "conf.high", "hr_high", "or_high"}

ML_METRIC_ALIASES = {"auc", "auroc", "auprc", "pr_auc", "f1", "f1_score", "accuracy", "precision", "recall", "sensitivity", "specificity", "rmse", "mae", "r2", "mcc"}
ML_PRED_ALIASES = {"y_true", "y_pred", "y_prob", "pred_prob", "predicted_prob", "true_label", "pred_label"}


def fingerprint_file(path: Path) -> tuple[str, str]:
    size = path.stat().st_size
    h = hashlib.sha256()
    if size <= FAST_HASH_THRESHOLD_BYTES:
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest(), "full_sha256"
    chunk_sz = 4 * 1024 * 1024
    h.update(f"size:{size}:".encode("utf-8"))
    with path.open("rb") as f:
        h.update(f.read(chunk_sz))
        f.seek(max(0, size - chunk_sz))
        h.update(f.read(chunk_sz))
    return h.hexdigest(), "fast_head_tail_4mb_sha256"


def _clean_val_for_json(v: Any) -> Any:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return round(float(v), 4)
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.isoformat()
    s = str(v)
    return s[:60] + ("..." if len(s) > 60 else "")


def inspect_h5ad(path: Path, base_file_info: dict[str, Any]) -> dict[str, Any]:
    """Zero-RAM inspection of AnnData .h5ad using h5py."""
    meta: dict[str, Any] = {
        "n_obs_cells": None, "n_vars_genes": None, "obs_columns": [],
        "var_columns": [], "obsm_embeddings": [], "layers": [],
        "uns_keys_sample": [], "x_storage_type": "unknown",
    }
    try:
        import h5py  # type: ignore

        with h5py.File(path, "r") as f:
            if "X" in f:
                x_obj = f["X"]
                if isinstance(x_obj, h5py.Dataset):
                    meta["x_storage_type"] = f"dense {x_obj.dtype} {tuple(x_obj.shape)}"
                    if len(x_obj.shape) == 2:
                        meta["n_obs_cells"], meta["n_vars_genes"] = int(x_obj.shape[0]), int(x_obj.shape[1])
                elif isinstance(x_obj, h5py.Group):
                    enc = x_obj.attrs.get("encoding-type", "sparse")
                    shape = x_obj.attrs.get("shape", None)
                    meta["x_storage_type"] = f"{enc} {tuple(int(s) for s in shape) if shape is not None else ''}".strip()
                    if shape is not None and len(shape) == 2:
                        meta["n_obs_cells"], meta["n_vars_genes"] = int(shape[0]), int(shape[1])
            if "obs" in f and isinstance(f["obs"], h5py.Group):
                meta["obs_columns"] = [k for k in f["obs"].keys() if not k.startswith("__")][:40]
                if meta["n_obs_cells"] is None and "_index" in f["obs"]:
                    meta["n_obs_cells"] = int(len(f["obs"]["_index"]))
            if "var" in f and isinstance(f["var"], h5py.Group):
                meta["var_columns"] = [k for k in f["var"].keys() if not k.startswith("__")][:40]
                if meta["n_vars_genes"] is None and "_index" in f["var"]:
                    meta["n_vars_genes"] = int(len(f["var"]["_index"]))
            if "obsm" in f and isinstance(f["obsm"], h5py.Group):
                meta["obsm_embeddings"] = list(f["obsm"].keys())[:20]
            if "layers" in f and isinstance(f["layers"], h5py.Group):
                meta["layers"] = list(f["layers"].keys())[:20]
            if "uns" in f and isinstance(f["uns"], h5py.Group):
                meta["uns_keys_sample"] = list(f["uns"].keys())[:20]
    except ImportError:
        meta["note"] = "当前 Python 缺少 h5py，请运行 pip install h5py 后重试。"
    except Exception as exc:
        meta["error"] = str(exc)

    n_cells = meta.get("n_obs_cells") or 0
    return {
        "file_info": base_file_info,
        "dataset_mode": "single_cell_object",
        "omics_archetype": "anndata_h5ad",
        "single_cell_summary": meta,
        "omics_pipeline_guidance": {
            "do_not_copy_raw_binary": True,
            "decouple_extract_then_plot": True,
            "require_hybrid_rasterization": bool(n_cells >= 5000 or n_cells == 0),
            "recommended_plot_types": ["embedding_plot", "box_violin_distribution", "heatmap_matrix", "bar_chart"],
            "notes": [
                "严禁将大型 .h5ad 复制进 01_raw_data/；在 data_snapshot_info.md 记录外部只读路径与快速指纹。",
                "强制【提取与绘图解耦】：先写 scripts/00_extract_plot_data.py（anndata backed='r' 或仅提取目标基因）导出轻量 CSV 到 02_plot_data/，再秒级迭代出图。",
                "细胞数 >= 5,000 时，散点/UMAP 导出矢量 PDF 必须设置 rasterized=True（Python）或 ggrastr::geom_point_rast(dpi=300)（R）。"
            ],
        },
    }


def _find_rscript() -> str | None:
    try:
        from env_probe import find_rscript_executable
        return find_rscript_executable()
    except Exception:
        pass
    return shutil.which("Rscript")


def inspect_rds(path: Path, base_file_info: dict[str, Any], rds_timeout: int = 300) -> dict[str, Any]:
    """Dispatch read-only .rds inspection to standalone zero-dependency scripts/inspect_rds.R."""
    rscript = _find_rscript()
    r_inspector = SCRIPT_DIR / "inspect_rds.R"
    summary: dict[str, Any] = {"rscript_available": bool(rscript), "inspector_script": str(r_inspector)}

    if rscript and r_inspector.is_file():
        try:
            res = subprocess.run(
                [rscript, str(r_inspector), str(path)],
                capture_output=True,
                text=True,
                timeout=rds_timeout,
            )
            parsed = None
            for ln in reversed((res.stdout or "").splitlines()):
                ln = ln.strip()
                if ln.startswith("{") and ln.endswith("}"):
                    try:
                        parsed = json.loads(ln)
                        break
                    except Exception:
                        pass
            if parsed is not None:
                summary.update(parsed)
            else:
                summary["ok"] = False
                summary["r_stderr_tail"] = "\n".join((res.stderr or res.stdout or "").strip().splitlines()[-8:])
        except subprocess.TimeoutExpired:
            summary["ok"] = False
            summary["error"] = f"读取该 .rds 超过 {rds_timeout}s 超时（文件体积 {base_file_info['size_mb']} MB），可用 --timeout 600 重试，或先在 RStudio 中导出轻量 CSV。"
        except Exception as exc:
            summary["ok"] = False
            summary["error"] = str(exc)
    else:
        summary["ok"] = False
        summary["note"] = "本机未检测到 Rscript，无法直接解析 .rds / .RData 对象。请在 R 中先将 UMAP 坐标、差异结果表或 Top Marker 矩阵导出为 CSV 放进 02_plot_data/。"

    archetype = summary.get("rds_archetype", "r_rds_object")
    req_rast = bool(summary.get("require_hybrid_rasterization", True))
    rec_types = summary.get("recommended_plot_types") or ["embedding_plot", "box_violin_distribution", "heatmap_matrix", "bar_chart"]
    notes = list(summary.get("notes") or [])
    notes.extend([
        "大型 .rds / .RData 严禁拷贝进 01_raw_data/；记录外部只读路径与快速指纹即可。",
        "强制【提取与绘图解耦】：先写 scripts/00_extract_plot_data.R 导出轻量 CSV 到 02_plot_data/，后续换配色/字号/图库风格秒级出图无需反复 readRDS()。"
    ])

    return {
        "file_info": base_file_info,
        "dataset_mode": "r_binary_object",
        "omics_archetype": archetype,
        "rds_summary": summary,
        "omics_pipeline_guidance": {
            "do_not_copy_raw_binary": True,
            "decouple_extract_then_plot": True,
            "require_hybrid_rasterization": req_rast,
            "has_unjoined_seurat_v5_layers": bool(summary.get("has_unjoined_layers", False)),
            "recommended_plot_types": rec_types,
            "notes": notes,
        },
    }


def read_table(path: Path, sheet: str | int | None = None, nrows: int | None = None) -> tuple[pd.DataFrame, list[str], str | None, str | None]:
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls", ".xlsm"}:
        xls = pd.ExcelFile(path)
        sheets = list(xls.sheet_names)
        if sheet is None:
            active = sheets[0]
        elif isinstance(sheet, int):
            active = sheets[sheet]
        elif sheet.isdigit() and sheet not in sheets and int(sheet) < len(sheets):
            active = sheets[int(sheet)]
        else:
            active = sheet
        return pd.read_excel(path, sheet_name=active, nrows=nrows), sheets, str(active), None

    sep = "\t" if suffix == ".tsv" else None
    last_err = None
    for enc in ["utf-8-sig", "utf-8", "gb18030", "gbk", "latin1"]:
        try:
            df = pd.read_csv(path, sep=sep, engine="python" if sep is None else "c", encoding=enc, nrows=nrows)
            return df, [], None, enc
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Unable to read file {path}: {last_err}")


def _detect_domain_archetype(df: pd.DataFrame, col_names: list[str]) -> dict[str, Any] | None:
    lower_map = {c.lower().strip(): c for c in col_names}
    lower_set = set(lower_map.keys())
    num_cols = [c for c in col_names if pd.api.types.is_numeric_dtype(df[c])]
    qc_cols = [c for c in col_names if QC_COL_RE.search(c)]

    # 1. Metabolomics / Lipidomics differential table (VIP + FC/log2FC + p/FDR, or m/z+RT+VIP/FC)
    vip_hits = [lower_map[k] for k in METAB_VIP_ALIASES if k in lower_set]
    lfc_hits = [lower_map[k] for k in DEG_LFC_ALIASES if k in lower_set]
    fc_hits = [lower_map[k] for k in METAB_FC_ALIASES if k in lower_set]
    padj_hits = [lower_map[k] for k in DEG_PADJ_ALIASES if k in lower_set]
    pval_hits = [lower_map[k] for k in DEG_PVAL_ALIASES if k in lower_set]
    mz_hits = [lower_map[k] for k in METAB_MZ_ALIASES if k in lower_set]
    rt_hits = [lower_map[k] for k in METAB_RT_ALIASES if k in lower_set]
    metab_id_hits = [lower_map[k] for k in METAB_ID_ALIASES if k in lower_set]

    if (vip_hits and (lfc_hits or fc_hits or padj_hits or pval_hits)) or (mz_hits and rt_hits and (vip_hits or lfc_hits or fc_hits)):
        vip_col = vip_hits[0] if vip_hits else None
        fc_col = lfc_hits[0] if lfc_hits else (fc_hits[0] if fc_hits else None)
        sig_col = padj_hits[0] if padj_hits else (pval_hits[0] if pval_hits else None)
        name_col = metab_id_hits[0] if metab_id_hits else col_names[0]
        sig_count = None
        if vip_col and sig_col:
            v_ser = pd.to_numeric(df[vip_col], errors="coerce")
            s_ser = pd.to_numeric(df[sig_col], errors="coerce")
            mask = (v_ser >= 1.0) & (s_ser < 0.05)
            if fc_col:
                f_ser = pd.to_numeric(df[fc_col], errors="coerce")
                if fc_col in lfc_hits:
                    mask = mask & (f_ser.abs() >= 1.0)
                else:
                    mask = mask & ((f_ser >= 2.0) | ((f_ser > 0) & (f_ser <= 0.5)))
            sig_count = int(mask.sum())

        return {
            "archetype": "metabolomics_diff_table",
            "domain": "metabolomics_lipidomics",
            "feature_col": name_col,
            "vip_col": vip_col,
            "fc_or_lfc_col": fc_col,
            "sig_col": sig_col,
            "mz_rt_cols": mz_hits + rt_hits,
            "qc_sample_cols": qc_cols,
            "n_features": int(len(df)),
            "significant_vip1_p05_count": sig_count,
            "recommended_plot_types": ["scatter_plot", "bar_chart", "heatmap_matrix", "box_violin_distribution"],
            "require_hybrid_rasterization": len(df) >= 5000,
            "notes": [
                f"识别为代谢组/脂质组差异结果表 ({len(df)} 个代谢物特征，VIP列={vip_col}，FC列={fc_col}，显著性列={sig_col}" + (f"，满足常规阈值={sig_count} 个" if sig_count is not None else "") + ")。",
                "推荐火山图 (scatter_plot，可用点大小映射 VIP)、Top-20 VIP 棒棒糖图 (bar_chart)、差异代谢物聚类热图 (heatmap_matrix) 及关键标志物箱线图。",
                ("检测到 QC 混样列 (" + ", ".join(qc_cols[:6]) + ")，如画 PCA 得分图建议保留 QC 组展示进样稳定性。" if qc_cols else "若同步进行 PCA/OPLS-DA，请先确认样本强度矩阵与分组表。")
            ],
        }

    # 2. Metabolomics / Lipidomics peak intensity matrix (m/z & RT or QC columns + numeric intensities)
    if ((mz_hits and rt_hits) or (metab_id_hits and qc_cols)) and len(num_cols) >= 4:
        quant_cols = [c for c in num_cols if c not in set(mz_hits + rt_hits)]
        arr = df[quant_cols[: min(50, len(quant_cols))]].to_numpy(dtype=float, copy=False)
        zero_or_na_pct = round(float(np.mean(np.isnan(arr) | (arr == 0))) * 100.0, 2) if arr.size else 0.0
        return {
            "archetype": "metabolomics_intensity_matrix",
            "domain": "metabolomics_lipidomics",
            "n_features": int(len(df)),
            "n_quant_samples": len(quant_cols),
            "qc_sample_cols": qc_cols,
            "mz_rt_cols": mz_hits + rt_hits,
            "zero_or_missing_pct_est": zero_or_na_pct,
            "recommended_plot_types": ["embedding_plot", "heatmap_matrix", "box_violin_distribution"],
            "require_hybrid_rasterization": len(df) >= 5000,
            "notes": [
                f"识别为代谢组/脂质组峰强定量矩阵 ({len(df)} features × {len(quant_cols)} samples，含 QC 列 {len(qc_cols)} 个，零值/缺失占比约 {zero_or_na_pct}%)。",
                "作图与多元统计前建议弹窗确认：① 80% 规则缺失过滤与半最小值/KNN 填补；② log10/log2 变换与 Pareto/UV 标准化；③ PCA 得分图展示 QC 聚集质控。"
            ],
        }

    # 3. Proteomics / PTMomics table (Accession/UniProt/LFQ/Phospho + REV__/CON__ screening)
    prot_id_hits = [lower_map[k] for k in PROT_ID_ALIASES if k in lower_set]
    prot_quant_cols = [c for c in num_cols if PROT_QUANT_RE.search(c)]
    if (prot_id_hits and (len(prot_quant_cols) >= 2 or len(num_cols) >= 4 or lfc_hits or pval_hits)) or len(prot_quant_cols) >= 4:
        decoy_hits = 0
        for id_c in (prot_id_hits[:3] if prot_id_hits else col_names[:2]):
            if df[id_c].dtype == object:
                decoy_hits = max(decoy_hits, int(df[id_c].dropna().astype(str).str.contains(PROT_DECOY_RE).sum()))
        q_cols = prot_quant_cols if prot_quant_cols else num_cols
        arr = df[q_cols[: min(50, len(q_cols))]].to_numpy(dtype=float, copy=False)
        miss_pct = round(float(np.mean(np.isnan(arr) | (arr == 0))) * 100.0, 2) if arr.size else 0.0
        return {
            "archetype": "proteomics_table",
            "domain": "proteomics_ptmomics",
            "id_cols": prot_id_hits[:5],
            "n_proteins_or_sites": int(len(df)),
            "n_quant_cols": len(q_cols),
            "decoy_or_contaminant_rows": decoy_hits,
            "zero_or_missing_pct_est": miss_pct,
            "recommended_plot_types": ["scatter_plot", "heatmap_matrix", "embedding_plot", "box_violin_distribution"],
            "require_hybrid_rasterization": len(df) >= 5000,
            "notes": [
                f"识别为蛋白质组/翻译后修饰组数据表 ({len(df)} 条目，定量列 {len(q_cols)} 个，零值/缺失约 {miss_pct}%)。",
                (f"【清洗预警】检测到 {decoy_hits} 行反库/污染条目 (REV__/CON__)，作图前务必在 00_clean_data 中过滤剔除！" if decoy_hits > 0 else "未检出明显 REV__/CON__ 标识，仍建议确认已做反库/污染过滤及 log2 转化与缺失值填补口径。")
            ],
        }

    # 4. Microbiome / Metagenomics abundance table (Taxa/OTU/ASV/k__p__g__ + high sparsity)
    micro_col_hits = [lower_map[k] for k in MICRO_COL_ALIASES if k in lower_set]
    has_taxa_prefix = False
    for c in col_names[:5]:
        if df[c].dtype == object:
            sample_s = df[c].dropna().astype(str).head(30)
            if len(sample_s) > 0 and float(sample_s.str.contains(MICRO_PREFIX_RE).mean()) >= 0.3:
                has_taxa_prefix = True
                break
    if (micro_col_hits or has_taxa_prefix) and len(num_cols) >= 3:
        arr = df[num_cols[: min(50, len(num_cols))]].to_numpy(dtype=float, copy=False)
        sparsity_pct = round(float(np.mean(np.isnan(arr) | (arr == 0))) * 100.0, 2) if arr.size else 0.0
        col_sums = np.nansum(arr, axis=0)
        med_sum = float(np.median(col_sums)) if col_sums.size else 0.0
        abund_scale = (
            "relative_abundance_0_to_1" if 0.9 <= med_sum <= 1.1
            else ("relative_abundance_0_to_100" if 90.0 <= med_sum <= 110.0 else "raw_counts_or_absolute")
        )
        return {
            "archetype": "microbiome_abundance_table",
            "domain": "microbiome_metagenomics",
            "taxa_cols": micro_col_hits[:5],
            "n_taxa": int(len(df)),
            "n_samples": len(num_cols),
            "sparsity_zero_pct": sparsity_pct,
            "abundance_scale_guess": abund_scale,
            "recommended_plot_types": ["bar_chart", "embedding_plot", "box_violin_distribution", "heatmap_matrix"],
            "require_hybrid_rasterization": False,
            "notes": [
                f"识别为微生物组/宏基因组丰度表 ({len(df)} taxa × {len(num_cols)} samples，零值稀疏度 {sparsity_pct}%，尺度推测: {abund_scale})。",
                "推荐门/属水平相对丰度堆叠柱状图 (bar_chart，取 Top 10 菌属 + Others)、PCoA/NMDS 分群图 (embedding_plot) 及 Alpha 多样性箱线图 (box_violin_distribution)。"
            ],
        }

    # 5. Bulk RNA-seq / scRNA-seq DEG table
    if lfc_hits and (padj_hits or pval_hits):
        lfc_col = lfc_hits[0]
        sig_col = padj_hits[0] if padj_hits else pval_hits[0]
        gene_col = next((c for c in col_names if c.lower() in {"gene", "symbol", "gene_symbol", "gene_name", "gene_id", "id", "unnamed: 0"}), col_names[0])
        lfc = pd.to_numeric(df[lfc_col], errors="coerce")
        sig = pd.to_numeric(df[sig_col], errors="coerce")
        valid = lfc.notna() & sig.notna()
        up_mask = valid & (lfc >= 1.0) & (sig < 0.05)
        down_mask = valid & (lfc <= -1.0) & (sig < 0.05)
        sub = df[valid].copy()
        sub["_sig"] = sig[valid]
        sub["_abslfc"] = lfc[valid].abs()
        top_genes = [
            {"gene": _clean_val_for_json(r[gene_col]), lfc_col: _clean_val_for_json(r[lfc_col]), sig_col: _clean_val_for_json(r[sig_col])}
            for _, r in sub.sort_values(["_sig", "_abslfc"], ascending=[True, False]).head(10).iterrows()
        ]
        return {
            "archetype": "deg_table",
            "domain": "transcriptomics",
            "gene_col": gene_col, "lfc_col": lfc_col, "sig_col": sig_col,
            "deg_counts_lfc1_p05": {
                "total_valid": int(valid.sum()), "up": int(up_mask.sum()),
                "down": int(down_mask.sum()), "not_significant": int(valid.sum() - up_mask.sum() - down_mask.sum()),
            },
            "top10_significant_genes": top_genes,
            "recommended_plot_types": ["scatter_plot", "heatmap_matrix"],
            "require_hybrid_rasterization": len(df) >= 5000,
            "notes": [
                f"识别为转录组差异表达基因表 (DEG Table, {len(df)} 行)：|{lfc_col}|>=1 & {sig_col}<0.05 下 Up={int(up_mask.sum())}, Down={int(down_mask.sum())}。",
                "推荐火山图/MA图 (scatter_plot)：仅标注 Top 10–20 核心基因，散点层开启混合栅格化 (rasterized=True / geom_point_rast)。",
            ],
        }

    # 6. Pathway Enrichment Table (GO / KEGG / GSEA / MetaboAnalyst)
    term_hits = [lower_map[k] for k in ENRICH_TERM_ALIASES if k in lower_set]
    stat_hits = [lower_map[k] for k in ENRICH_STAT_ALIASES if k in lower_set]
    if term_hits and len(stat_hits) >= 2:
        return {
            "archetype": "enrichment_table",
            "domain": "functional_enrichment",
            "term_col": term_hits[0], "stat_cols": stat_hits, "total_pathways": int(len(df)),
            "recommended_plot_types": ["scatter_plot", "bar_chart"],
            "require_hybrid_rasterization": False,
            "notes": [f"识别为功能/代谢通路富集表 ({len(df)} 条通路)，推荐气泡图 (scatter_plot) 或条形图 (bar_chart)，取 Top 15–20 条通路并自动对长通路名折行。"],
        }

    # 7. Clinical Survival Table (Time + Binary 0/1 Event/Status)
    time_hits = [lower_map[k] for k in SURV_TIME_ALIASES if k in lower_set and pd.api.types.is_numeric_dtype(df[lower_map[k]])]
    event_hits = []
    for k in SURV_EVENT_ALIASES:
        if k in lower_set:
            col = lower_map[k]
            uniq = set(df[col].dropna().unique().tolist())
            if uniq.issubset({0, 1, 0.0, 1.0, True, False}):
                event_hits.append(col)
    if time_hits and event_hits:
        ev_col = event_hits[0]
        t_col = time_hits[0]
        n_events = int((df[ev_col].astype(float) == 1).sum())
        return {
            "archetype": "clinical_survival_table",
            "domain": "clinical_survival",
            "time_col": t_col,
            "event_col": ev_col,
            "n_subjects": int(len(df)),
            "n_events": n_events,
            "event_rate_pct": round(n_events / max(1, len(df)) * 100.0, 1),
            "recommended_plot_types": ["line_chart", "scatter_plot"],
            "require_hybrid_rasterization": False,
            "notes": [
                f"识别为临床生存分析表 (n={len(df)}，时间列={t_col}，结局列={ev_col}，终点事件={n_events} 例 / {round(n_events / max(1, len(df)) * 100.0, 1)}%)。",
                "推荐绘制 Kaplan-Meier 生存曲线 (line_chart，叠加 95% CI、风险人数表 Risk Table 与 Log-rank P 值) 及多因素 Cox 森林图。"
            ],
        }

    # 8. Regression Forest Plot Table (HR/OR/RR/Beta + 95% CI Lower/Upper)
    eff_hits = [lower_map[k] for k in FOREST_EFFECT_ALIASES if k in lower_set]
    low_hits = [lower_map[k] for k in FOREST_LOW_ALIASES if k in lower_set]
    high_hits = [lower_map[k] for k in FOREST_HIGH_ALIASES if k in lower_set]
    if eff_hits and low_hits and high_hits:
        return {
            "archetype": "regression_forest_table",
            "domain": "clinical_epidemiology",
            "effect_col": eff_hits[0],
            "ci_low_col": low_hits[0],
            "ci_high_col": high_hits[0],
            "n_items": int(len(df)),
            "recommended_plot_types": ["scatter_plot", "bar_chart"],
            "require_hybrid_rasterization": False,
            "notes": [
                f"识别为回归效应值/森林图汇总表 ({len(df)} 项，效应列={eff_hits[0]}，CI=[{low_hits[0]}, {high_hits[0]}])。",
                "推荐绘制发表级森林图 (Forest Plot)：HR/OR 采用对数 X 轴并标出参考虚线 (=1)，右侧对齐标注精确 HR/OR (95% CI) 与 P 值。"
            ],
        }

    # 9. ML Benchmark / Prediction / SHAP Table
    ml_metric_hits = [lower_map[k] for k in ML_METRIC_ALIASES if k in lower_set]
    ml_pred_hits = [lower_map[k] for k in ML_PRED_ALIASES if k in lower_set]
    shap_cols = [c for c in col_names if "shap" in c.lower()]
    if len(ml_metric_hits) >= 2 or len(ml_pred_hits) >= 2 or len(shap_cols) >= 2:
        return {
            "archetype": "ml_evaluation_table",
            "domain": "machine_learning",
            "metric_cols": ml_metric_hits,
            "prediction_cols": ml_pred_hits,
            "shap_cols_count": len(shap_cols),
            "recommended_plot_types": ["benchmark_performance", "line_chart", "heatmap_matrix", "bar_chart"],
            "require_hybrid_rasterization": len(df) >= 5000,
            "notes": [
                "识别为机器学习评测/预测/SHAP 解释结果表，推荐多模型横向对比图 (benchmark_performance)、ROC/PR 曲线 (line_chart) 或混淆矩阵 (heatmap_matrix)。"
            ],
        }

    # 10. Large Gene Expression Matrix (Genes x Samples)
    if len(df) >= 1000 and len(num_cols) >= 4 and len(num_cols) >= len(col_names) - 2:
        sample_vals = df[num_cols[: min(10, len(num_cols))]].to_numpy(dtype=float, copy=False)
        finite = sample_vals[np.isfinite(sample_vals)]
        vmax = float(finite.max()) if finite.size else 0.0
        vmin = float(finite.min()) if finite.size else 0.0
        is_int_like = bool(finite.size and np.allclose(finite[:5000], np.round(finite[:5000])))
        scale_guess = (
            "raw_counts_integer" if (is_int_like and vmin >= 0 and vmax > 100)
            else ("zscore_or_logfc_centered" if vmin < 0 else ("log_normalized" if vmax <= 30 else "tpm_fpkm_linear"))
        )
        return {
            "archetype": "expression_matrix",
            "domain": "transcriptomics",
            "n_features_rows": int(len(df)), "n_numeric_samples": len(num_cols),
            "sample_cols_preview": num_cols[:20],
            "value_range_estimate": [round(vmin, 3), round(vmax, 3)],
            "scale_guess": scale_guess,
            "recommended_plot_types": ["embedding_plot", "heatmap_matrix", "box_violin_distribution"],
            "require_hybrid_rasterization": True,
            "notes": [
                f"识别为大规模基因表达矩阵 ({len(df)} features × {len(num_cols)} samples，尺度推测: {scale_guess})。",
                "严禁直接对全部基因画热图！应先通过 scripts/00_extract_plot_data 筛选 Top-N HVGs 或目标 DEGs 并标准化后导出至 02_plot_data/。"
            ],
        }
    return None


def inspect_file(file_path: str | Path, sheet: str | None = None, rds_timeout: int = 300) -> dict[str, Any]:
    path = Path(file_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Data file not found: {path}")

    st = path.stat()
    fp, fp_mode = fingerprint_file(path)
    base_file_info: dict[str, Any] = {
        "path": os.path.abspath(str(path)), "name": path.name,
        "size_bytes": st.st_size, "size_mb": round(st.st_size / (1024 * 1024), 2),
        "modified_time": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": fp, "fingerprint_mode": fp_mode,
    }

    suffix = path.suffix.lower()
    if suffix == ".h5ad":
        return inspect_h5ad(path, base_file_info)
    if suffix in {".rds", ".rdata", ".rda"}:
        return inspect_rds(path, base_file_info, rds_timeout=rds_timeout)

    bounded_nrows = 50000 if st.st_size > 100 * 1024 * 1024 else None
    df, sheet_names, active_sheet, encoding = read_table(path, sheet=sheet, nrows=bounded_nrows)
    rows, cols = df.shape
    col_names = [str(c) for c in df.columns.tolist()]
    df.columns = col_names

    base_file_info.update({
        "encoding": encoding, "sheet_names": sheet_names, "active_sheet": active_sheet,
        "has_multiple_sheets": len(sheet_names) > 1, "truncated_read_nrows": bounded_nrows,
    })

    preview_cols = col_names[:20]
    preview_head = [{c: _clean_val_for_json(r[c]) for c in preview_cols} for _, r in df.head(5).iterrows()]

    has_chinese = any(CJK_RE.search(c) for c in col_names[:100])
    if not has_chinese:
        for c in col_names[:30]:
            if df[c].dtype == object and CJK_RE.search(" ".join(df[c].dropna().astype(str).head(20).tolist())):
                has_chinese = True
                break

    domain_info = _detect_domain_archetype(df, col_names)
    heavy_omics_archetypes = {
        "deg_table", "expression_matrix", "metabolomics_diff_table",
        "metabolomics_intensity_matrix", "proteomics_table", "microbiome_abundance_table"
    }
    is_large_or_heavy_omics = (
        st.st_size >= LARGE_TABLE_BYTES
        or rows >= LARGE_ROW_THRESHOLD
        or cols >= LARGE_COL_THRESHOLD
        or (domain_info is not None and domain_info.get("archetype") in heavy_omics_archetypes)
    )

    if is_large_or_heavy_omics:
        return {
            "file_info": base_file_info,
            "dataset_mode": "large_omics_tabular",
            "shape": [int(rows), int(cols)],
            "columns_total": int(cols),
            "columns_preview_first30": col_names[:30],
            "preview_head": preview_head,
            "data_hygiene_warnings": {
                "unnamed_columns_first100": [c for c in col_names[:100] if c.startswith("Unnamed:")],
                "missing_counts_first30_cols": {c: int(df[c].isna().sum()) for c in col_names[:30] if df[c].isna().sum() > 0},
                "contains_chinese_labels": has_chinese,
                "large_table_fast_mode_active": True,
            },
            "omics_detection": domain_info or {
                "archetype": "large_generic_table",
                "require_hybrid_rasterization": rows >= 5000,
                "notes": [f"检测到大型表格 ({rows} 行 × {cols} 列)，已跳过全量相关性与逐列正态性检验以防内存/Token 溢出。"],
            },
            "omics_pipeline_guidance": {
                "do_not_copy_raw_binary": st.st_size > 50 * 1024 * 1024,
                "decouple_extract_then_plot": True,
                "require_hybrid_rasterization": bool(rows >= 5000),
            },
        }

    # Standard tabular mode (also includes full hygiene + group counts for clinical survival / forest / ML / enrichment)
    unnamed_cols = [c for c in col_names if c.startswith("Unnamed:")]
    suspected_footer_rows = []
    for idx in range(max(0, rows - 3), rows):
        row_vals = [str(v).strip() for v in df.iloc[idx].tolist() if pd.notna(v)]
        if any(k in " ".join(row_vals).lower() for k in FOOTER_KEYWORDS):
            suspected_footer_rows.append({"row_index": idx, "excel_row": idx + 2, "sample": " | ".join(row_vals[:4])})

    zero_only_cols, constant_cols, dirty_numeric_cols, active_numeric_cols = [], [], [], []
    categorical_summary, numeric_summary = {}, {}

    for c in col_names:
        ser = df[c]
        n_missing = int(ser.isna().sum())
        non_null = ser.dropna()
        if pd.api.types.is_numeric_dtype(ser):
            vals = non_null.astype(float)
            n_valid = len(vals)
            if n_valid == 0:
                constant_cols.append(c)
                continue
            n_zero = int((vals == 0).sum())
            det_rate = round((n_valid - n_zero) / n_valid * 100.0, 1)
            if (vals == 0).all():
                zero_only_cols.append(c)
                continue
            if vals.nunique() <= 1:
                constant_cols.append(c)
                continue
            active_numeric_cols.append(c)
            q1, med, q3 = float(vals.quantile(0.25)), float(vals.median()), float(vals.quantile(0.75))
            iqr = q3 - q1
            skew = float(vals.skew()) if n_valid >= 3 else 0.0
            shapiro_p, is_normal = None, None
            if sp_stats is not None and 3 <= n_valid <= 5000 and float(vals.std()) > 0:
                try:
                    _, sp_p = sp_stats.shapiro(vals.values)
                    shapiro_p, is_normal = float(sp_p), bool(sp_p >= 0.05)
                except Exception:
                    pass
            outlier_indices = []
            if iqr > 0:
                outlier_indices.extend(df.index[((ser < (q1 - 1.5 * iqr)) | (ser > (q3 + 1.5 * iqr))).fillna(False)].tolist())
            if (vals > 0).all() and med > 0:
                outlier_indices.extend(df.index[(ser < (0.05 * med)).fillna(False)].tolist())
            outlier_indices = sorted(set(int(i) for i in outlier_indices))
            numeric_summary[c] = {
                "n_valid": n_valid, "n_missing": n_missing, "n_zero": n_zero, "detection_rate_pct": det_rate,
                "mean": round(float(vals.mean()), 4), "sd": round(float(vals.std()), 4),
                "median": round(med, 4), "iqr": round(iqr, 4),
                "min": round(float(vals.min()), 4), "max": round(float(vals.max()), 4),
                "skewness": round(skew, 3),
                "shapiro_p": round(shapiro_p, 6) if shapiro_p is not None else None,
                "is_normal_alpha05": is_normal,
                "outlier_count": len(outlier_indices), "outlier_row_indices_sample": outlier_indices[:5],
            }
        else:
            str_vals = non_null.astype(str).str.strip()
            coerced = pd.to_numeric(str_vals, errors="coerce")
            num_ratio = float(coerced.notna().mean()) if len(str_vals) > 0 else 0.0
            if 0.5 <= num_ratio < 1.0:
                dirty_numeric_cols.append({
                    "column": c, "numeric_parseable_pct": round(num_ratio * 100.0, 1),
                    "non_numeric_examples": sorted(set(str_vals[coerced.isna()].tolist()))[:8],
                })
            nunique = int(str_vals.nunique())
            if 1 <= nunique <= 20:
                categorical_summary[c] = {
                    "n_unique": nunique, "n_missing": n_missing,
                    "counts": {str(k): int(v) for k, v in str_vals.value_counts().to_dict().items()},
                }

    high_corrs = []
    corr_cols = active_numeric_cols[:30]
    if len(corr_cols) >= 2:
        corr_mat = df[corr_cols].corr(method="spearman")
        for i in range(len(corr_cols)):
            for j in range(i + 1, len(corr_cols)):
                val = corr_mat.iloc[i, j]
                if pd.notna(val) and abs(float(val)) >= 0.70:
                    high_corrs.append({"col_a": corr_cols[i], "col_b": corr_cols[j], "spearman_rho": round(float(val), 3)})
        high_corrs.sort(key=lambda x: abs(x["spearman_rho"]), reverse=True)

    non_normal_cnt = sum(1 for v in numeric_summary.values() if v.get("is_normal_alpha05") is False)
    zero_inflated_cnt = sum(1 for v in numeric_summary.values() if v.get("detection_rate_pct", 100.0) < 95.0)
    rec_reasons = []
    if non_normal_cnt > 0 or zero_inflated_cnt > 0:
        stat_family = "non_parametric"
        rec_reasons.append(f"检测到 {non_normal_cnt}/{len(numeric_summary)} 个活跃数值列偏离正态分布（或含零值/右偏），推荐非参数检验（Mann-Whitney U / Kruskal-Wallis + Dunn）与 Spearman 秩相关。")
    else:
        stat_family = "parametric_or_check_variance"
        rec_reasons.append("数值列整体近似正态分布，可结合方差齐性检验选择 Welch/Student t-test 或 ANOVA + Tukey。")
    if high_corrs:
        rec_reasons.append(f"发现 {len(high_corrs)} 对高相关变量（最高 {high_corrs[0]['col_a']} vs {high_corrs[0]['col_b']} rho={high_corrs[0]['spearman_rho']}），建议排查稀释/基线混杂并做偏相关或分层检验。")

    out: dict[str, Any] = {
        "file_info": base_file_info, "dataset_mode": "standard_tabular",
        "shape": [int(rows), int(cols)], "columns": col_names, "preview_head": preview_head,
        "data_hygiene_warnings": {
            "unnamed_columns": unnamed_cols, "zero_only_columns": zero_only_cols,
            "constant_columns": constant_cols, "suspected_footer_rows": suspected_footer_rows,
            "dirty_numeric_columns": dirty_numeric_cols, "contains_chinese_labels": has_chinese,
            "needs_cleaning": bool(unnamed_cols or zero_only_cols or suspected_footer_rows or dirty_numeric_cols),
        },
        "categorical_columns": categorical_summary, "numeric_columns": numeric_summary,
        "high_correlations_top15": high_corrs[:15],
        "recommended_stat_approach": {"family": stat_family, "notes": rec_reasons},
    }
    if domain_info is not None:
        out["domain_detection"] = domain_info
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic multi-omics data inspector for sciplot-flow-skill v1.0.0")
    parser.add_argument("file", help="Path to .xlsx/.xls/.csv/.tsv/.h5ad/.rds/.RData/.rda data file")
    parser.add_argument("--sheet", default=None)
    parser.add_argument("--timeout", type=int, default=300, help="Timeout in seconds for reading large .rds files (default: 300)")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    result = inspect_file(args.file, sheet=args.sheet, rds_timeout=args.timeout)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
