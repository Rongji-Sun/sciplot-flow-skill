#!/usr/bin/env python3
"""
Unified deterministic CLI for sciplot-flow-skill v1.0.0.
Subcommands:
  - init          : Initialize standard workspace (01_raw_data / 02_plot_data / 03_figures_work)
  - scan-dir      : Zero-RAM inventory of a directory containing multiple .rds / .h5ad / tabular files
  - probe         : Probe Python envs, optional R + packages, AgentFigureGallery, LIVING_STYLE_GUIDE, CJK fonts, proxy
  - inspect       : Zero-boilerplate data inspection (standard tabular, multi-omics, .h5ad, .rds via inspect_rds.R)
  - gallery       : status / sessions / open / bundle / feedback
  - make-task-dir : Create timestamped audit directory under 03_figures_work/
  - audit-env     : Snapshot exact Python/R versions and packages into environment_versions.txt
  - check-image   : Quick PNG sanity check (non-empty, dimensions, non-blank canvas)
  - shortcut      : Generate or refresh OS-native Desktop Shortcut bound to actual AgentFigureGallery path
  - doctor        : Human-readable full-stack health check
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(os.path.abspath(os.path.dirname(__file__)))
SKILL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from env_probe import probe_all, probe_gallery, probe_python_environments, probe_r_environment
from gallery_helper import (
    bundle_sessions, is_port_open, is_ssh_session, list_sessions, open_gallery_sessions, submit_feedback
)

DATA_EXTS = {".csv", ".tsv", ".xlsx", ".xls", ".xlsm", ".txt", ".rds", ".rdata", ".rda", ".h5ad", ".mtx"}

WORKSPACE_README = """# 科研作图项目工作区说明 (sciplot-flow-skill)

- `01_raw_data/`：原始实验导出表（**只读归档，绝不覆写**；>50MB 的大型多组学/单细胞 `.rds`/`.h5ad` 无需拷贝至此，登记外部只读路径即可）。
- `02_plot_data/`：整理好的干净/轻量作图数据（脚本用相对路径引用此处，确保秒级迭代与复现）。
- `03_figures_work/`：历次作图的时间戳核查归档目录（含 `scripts/`、`figures/`、`audit/`、`references/`）。
"""


def cmd_init(args: argparse.Namespace) -> int:
    proj_root = Path(os.path.abspath(os.path.expanduser(args.root)))
    raw_dir, plot_dir, work_dir = proj_root / "01_raw_data", proj_root / "02_plot_data", proj_root / "03_figures_work"
    for d in (raw_dir, plot_dir, work_dir):
        d.mkdir(parents=True, exist_ok=True)
    readme_path = proj_root / "README_WORKSPACE.md"
    readme_created = False
    if not readme_path.exists():
        readme_path.write_text(WORKSPACE_README, encoding="utf-8", newline="\n")
        readme_created = True
    scan = lambda d: sorted(f.name for f in d.iterdir() if f.is_file() and f.suffix.lower() in DATA_EXTS and not f.name.startswith("~$"))
    raw_files, plot_files = scan(raw_dir), scan(plot_dir)
    print(json.dumps({
        "ok": True, "project_root": str(proj_root),
        "directories": {"raw_data": str(raw_dir), "plot_data": str(plot_dir), "figures_work": str(work_dir)},
        "readme_created": readme_created,
        "existing_files": {"01_raw_data": raw_files, "02_plot_data": plot_files},
        "has_any_data": bool(raw_files or plot_files),
    }, ensure_ascii=False, indent=2))
    return 0


def _detect_exported_scrna_bundle_in_dir(d: Path) -> dict[str, object] | None:
    """Detect lightweight exported single-cell bundle (metadata.csv + *_embeddings.csv + optional counts.mtx)."""
    if not d.is_dir():
        return None
    fnames = {f.name.lower(): f.name for f in d.iterdir() if f.is_file() and not f.name.startswith(("~$", "."))}
    meta_files = [orig for low, orig in fnames.items() if low.endswith((".csv", ".tsv")) and ("metadata" in low or low == "meta.csv")]
    emb_files = [
        orig for low, orig in fnames.items()
        if low.endswith((".csv", ".tsv")) and any(k in low for k in ("umap", "tsne", "embedding", "harmony", "pca"))
    ]
    if not (meta_files and emb_files):
        return None
    mtx_files = [orig for low, orig in fnames.items() if low.endswith(".mtx")]
    gene_files = [orig for low, orig in fnames.items() if low in {"genes.csv", "features.csv", "genes.tsv", "features.tsv"}]
    barcode_files = [orig for low, orig in fnames.items() if low in {"barcodes.csv", "barcodes.tsv"}]
    return {
        "bundle_type": "exported_scrna_bundle",
        "bundle_dir": str(d),
        "metadata_files": sorted(meta_files),
        "embedding_files": sorted(emb_files),
        "sparse_matrix_files": sorted(mtx_files),
        "genes_files": sorted(gene_files),
        "barcodes_files": sorted(barcode_files),
        "has_sparse_expression": bool(mtx_files and gene_files and barcode_files),
        "recommendation": "检测到已导出的单细胞轻量化套装（metadata + embeddings + 可选稀疏矩阵），请优先直接读取这些轻量文件，无需加载大型 .rds/.RData 对象！"
    }


def cmd_scan_dir(args: argparse.Namespace) -> int:
    """Zero-RAM inventory of a folder with multiple .rds / .RData / .h5ad / tabular files & exported scRNA bundles."""
    target = Path(os.path.abspath(os.path.expanduser(args.dir)))
    if not target.is_dir():
        print(json.dumps({"ok": False, "error": f"Directory not found: {target}"}, ensure_ascii=False))
        return 1

    ext_filter = None
    if args.ext:
        ext_filter = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in args.ext}

    it = target.rglob("*") if args.recursive else target.iterdir()
    items = []
    candidate_bundle_dirs: list[Path] = [target]
    if args.recursive:
        for p in target.rglob("*"):
            if p.is_dir() and not p.name.startswith("."):
                candidate_bundle_dirs.append(p)
    else:
        # Also inspect immediate child subdirectories (e.g. for_python/, exported/) for scRNA bundles
        for p in target.iterdir():
            if p.is_dir() and not p.name.startswith("."):
                candidate_bundle_dirs.append(p)

    for p in it:
        if not p.is_file() or p.name.startswith("~$") or p.name.startswith("."):
            continue
        ext = p.suffix.lower()
        if ext_filter is not None:
            if ext not in ext_filter:
                continue
        elif ext not in DATA_EXTS:
            continue
        st = p.stat()
        size_mb = round(st.st_size / (1024 * 1024), 2)
        if ext in {".rds", ".rdata", ".rda", ".h5ad"}:
            cat = "omics_binary_object"
        elif ext == ".mtx":
            cat = "sparse_matrix"
        elif size_mb >= 15.0:
            cat = "large_tabular"
        else:
            cat = "standard_tabular"
        items.append({
            "name": p.name,
            "relative_path": p.relative_to(target).as_posix(),
            "abs_path": str(p),
            "ext": ext,
            "size_mb": size_mb,
            "category": cat,
            "modified_time": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
            "mtime_ts": st.st_mtime,
        })

    items.sort(key=lambda x: x["mtime_ts"], reverse=True)
    for x in items:
        x.pop("mtime_ts", None)

    detected_bundles = []
    seen_bdirs: set[str] = set()
    for bdir in candidate_bundle_dirs:
        bkey = str(bdir)
        if bkey in seen_bdirs:
            continue
        seen_bdirs.add(bkey)
        binfo = _detect_exported_scrna_bundle_in_dir(bdir)
        if binfo is not None:
            detected_bundles.append(binfo)

    note = (
        "零内存扫描完成！已发现导出的单细胞轻量化套装 (exported_scrna_bundle)，建议优先直接读取轻量 metadata + embeddings，跳过加载大型 .rds/.RData。"
        if detected_bundles
        else "零内存扫描完成（未调用 readRDS/load/h5py 加载数据）。请弹窗让用户勾选本次作图涉及的 1-2 个目标文件后再执行 inspect。"
    )

    print(json.dumps({
        "ok": True,
        "scanned_dir": str(target),
        "recursive": bool(args.recursive),
        "total_files": len(items),
        "rds_count": sum(1 for x in items if x["ext"] == ".rds"),
        "rdata_count": sum(1 for x in items if x["ext"] in {".rdata", ".rda"}),
        "h5ad_count": sum(1 for x in items if x["ext"] == ".h5ad"),
        "detected_scrna_bundles": detected_bundles,
        "files": items[: args.limit],
        "note": note,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_probe(_args: argparse.Namespace) -> int:
    print(json.dumps(probe_all(), ensure_ascii=False, indent=2))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    suffix = Path(args.file).suffix.lower()
    need_pandas = importlib.util.find_spec("pandas") is None
    need_openpyxl = suffix in {".xlsx", ".xlsm"} and importlib.util.find_spec("openpyxl") is None
    need_h5py = suffix == ".h5ad" and importlib.util.find_spec("h5py") is None
    if need_pandas or need_openpyxl or need_h5py:
        rec = probe_python_environments().get("recommended")
        if rec and rec.get("cmd") and "pandas" in rec.get("installed", []):
            cmd = [*rec["cmd"], str(SCRIPT_DIR / "inspect_data.py"), args.file, "--timeout", str(args.timeout)]
            if args.sheet is not None:
                cmd.extend(["--sheet", args.sheet])
            if args.out is not None:
                cmd.extend(["--out", args.out])
            return subprocess.run(cmd).returncode
    from inspect_data import inspect_file
    payload = json.dumps(inspect_file(args.file, sheet=args.sheet, rds_timeout=args.timeout), ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


def cmd_make_task_dir(args: argparse.Namespace) -> int:
    proj_root = Path(os.path.abspath(os.path.expanduser(args.root)))
    work_root = proj_root / "03_figures_work"
    work_root.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9_\u4e00-\u9fff\-]+", "_", args.name.strip()).strip("_") or "figure_task"
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    task_dir = work_root / f"fig_work_{ts}_{slug}"
    idx = 2
    while task_dir.exists():
        task_dir = work_root / f"fig_work_{ts}_{slug}_{idx}"
        idx += 1
    subdirs = {k: task_dir / k for k in ("references", "scripts", "figures", "audit")}
    for d in subdirs.values():
        d.mkdir(parents=True, exist_ok=True)
    print(json.dumps({"ok": True, "task_dir": str(task_dir), "subdirs": {k: str(v) for k, v in subdirs.items()}}, ensure_ascii=False, indent=2))
    return 0


def cmd_audit_env(args: argparse.Namespace) -> int:
    out_path = Path(args.out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"Timestamp: {datetime.now().isoformat(timespec='seconds')}", f"Language: {args.lang}"]
    if args.lang == "r":
        r_info = probe_r_environment()
        if not r_info.get("rscript_bin"):
            lines.append("ERROR: Rscript not found.")
        else:
            lines.append(f"Rscript: {r_info['rscript_bin']}")
            res = subprocess.run([r_info["rscript_bin"], "-e", "sessionInfo()"], capture_output=True, text=True)
            lines.append("\n--- R sessionInfo() ---\n" + (res.stdout or res.stderr))
    else:
        rec = probe_python_environments().get("recommended")
        cmd = rec["cmd"] if rec else [sys.executable]
        lines.append(f"Python Command Prefix: {' '.join(cmd)}")
        lines.append(f"Python Version: {(subprocess.run([*cmd, '--version'], capture_output=True, text=True).stdout or '').strip()}")
        lines.append("\n--- pip list ---\n" + (subprocess.run([*cmd, "-m", "pip", "list"], capture_output=True, text=True).stdout or ""))
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"ok": True, "audit_file": str(out_path)}, ensure_ascii=False))
    return 0


def cmd_check_image(args: argparse.Namespace) -> int:
    p = Path(args.image).expanduser()
    if not p.is_file() or p.stat().st_size == 0:
        print(json.dumps({"ok": False, "error": "Missing or empty image", "path": str(p)}, ensure_ascii=False))
        return 1
    info: dict[str, object] = {"ok": True, "path": str(p), "size_bytes": p.stat().st_size}
    try:
        from PIL import Image
        with Image.open(p) as im:
            info["width_px"], info["height_px"] = im.size
            info["mode"] = im.mode
            is_solid = all(lo == hi for lo, hi in im.convert("RGB").getextrema())
            info["is_blank_or_solid_color"] = is_solid
            if is_solid:
                info["ok"] = False
                info["warning"] = "Image appears to be a single solid color (possibly blank plot)."
    except Exception:
        info["pil_note"] = "Pillow unavailable; basic file size check passed."
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info["ok"] else 1


def cmd_shortcut(args: argparse.Namespace) -> int:
    g_root = args.gallery_dir or probe_gallery().get("gallery_root")
    if not g_root:
        print(json.dumps({"ok": False, "error": "AgentFigureGallery not found; pass --gallery-dir"}, ensure_ascii=False))
        return 1
    if str(SKILL_ROOT) not in sys.path:
        sys.path.insert(0, str(SKILL_ROOT))
    from install import create_desktop_shortcut
    sc = create_desktop_shortcut(Path(g_root), port=args.port)
    print(json.dumps({"ok": sc is not None, "shortcut": str(sc) if sc else None, "gallery_root": g_root}, ensure_ascii=False, indent=2))
    return 0 if sc else 1


def cmd_gallery(args: argparse.Namespace) -> int:
    if args.gallery_cmd == "status":
        g = probe_gallery()
        g["server_running_8765"] = is_port_open("127.0.0.1", 8765)
        g["is_ssh_remote"] = is_ssh_session()
        print(json.dumps(g, ensure_ascii=False, indent=2))
        return 0 if g.get("installed") else 1
    if args.gallery_cmd == "sessions":
        print(json.dumps(list_sessions(today_only=args.today, limit=args.limit), ensure_ascii=False, indent=2))
        return 0
    if args.gallery_cmd == "open":
        res = open_gallery_sessions(args.plot_types, limit=args.limit, port=args.port)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.gallery_cmd == "bundle":
        res = bundle_sessions(args.sessions, out_dir=args.out_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.gallery_cmd == "feedback":
        res = submit_feedback(args.figure, verdict=args.verdict, notes=args.notes)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    return 1


def cmd_doctor(_args: argparse.Namespace) -> int:
    info = probe_all()
    print("=" * 64)
    print("  sciplot-flow-skill v1.0.0 全栈环境体检 (Doctor)")
    print("=" * 64)
    py = info["python"]
    if py["ready_for_plotting"]:
        print(f"[OK]   Python 绘图环境 : {py['recommended_label']} (Python {py['version']})")
        print(f"       执行命令前缀    : {' '.join(py['recommended_cmd'])}")
    elif py["recommended_cmd"]:
        print(f"[WARN] Python 绘图环境 : {py['recommended_label']} (缺核心包: {', '.join(py['missing_essential'])})")
    else:
        print("[FAIL] Python 绘图环境 : 未检测到可用环境")
    if py["missing_packages"]:
        print(f"[INFO] Python 可选缺失 : {', '.join(py['missing_packages'])}")
    r = info["r"]
    if r["available"]:
        print(f"[OK]   R 绘图环境      : 已就绪 ({r.get('version', 'Rscript')}, 含 ggplot2)")
        if r.get("missing_packages"):
            print(f"[INFO] R 可选缺失包    : {', '.join(r['missing_packages'])} (运行 Rscript scripts/install_r_packages.R 一键补齐)")
    elif r.get("r_installed"):
        print("[WARN] R 绘图环境      : 已装 R 但缺 ggplot2 (运行 Rscript scripts/install_r_packages.R 一键补齐)")
    else:
        print("[INFO] R 绘图环境      : 未安装（正常：弹窗将自动隐藏 R 选项，全走 Python）")
    g = info["gallery"]
    if g["installed"] and g["pack_status"] == "full_public_ready":
        print(f"[OK]   AgentFigureGallery : 完整图库就绪 ({g['candidate_total']} 张参考图)")
        print(f"       实际安装路径       : {g['gallery_root']} ({g['source']})")
    elif g["installed"]:
        print(f"[WARN] AgentFigureGallery : 已安装 ({g['gallery_root']})，状态={g['pack_status']}，候选图={g['candidate_total']}")
    else:
        print("[WARN] AgentFigureGallery : 未检测到（运行 python install.py 一键配置完整图库）")
    if g.get("living_style_guide"):
        print(f"[OK]   个人审美记忆库     : 已检测到 {g['living_style_guide']}")
    cjk = info["cjk_fonts"]
    print(f"[{'OK' if cjk['has_cjk_font'] else 'WARN'}]   中文字体支持    : {'推荐 ' + cjk['recommended_font'] if cjk['has_cjk_font'] else '未检测到常见 CJK 字体'}")
    dsh_bin = shutil.which("dsh")
    print(f"[{'OK' if dsh_bin else 'INFO'}] DeepSeek Harness: {'已检测到 (' + dsh_bin + ')' if dsh_bin else '未在 PATH 中检测到 dsh'}")
    for w in info["proxy"].get("warnings", []):
        print(f"[WARN] 代理配置提醒    : {w}")
    print("=" * 64)
    return 0 if py["ready_for_plotting"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="sciplot-flow-skill v1.0.0 unified CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize standard workspace directories")
    p_init.add_argument("--root", default=".")
    p_init.set_defaults(func=cmd_init)

    p_scan = sub.add_parser("scan-dir", help="Zero-RAM scan of a directory with multiple .rds/.RData/.h5ad/tabular files & exported scRNA bundles")
    p_scan.add_argument("dir", help="Target directory path")
    p_scan.add_argument("--recursive", action="store_true")
    p_scan.add_argument("--ext", nargs="+", default=None, help="Filter by extensions, e.g. --ext .rds .csv")
    p_scan.add_argument("--limit", type=int, default=50)
    p_scan.set_defaults(func=cmd_scan_dir)

    p_probe = sub.add_parser("probe", help="Probe environments and output JSON")
    p_probe.set_defaults(func=cmd_probe)

    p_inspect = sub.add_parser("inspect", help="Inspect tabular/multi-omics/.h5ad/.rds/.RData data without boilerplate code")
    p_inspect.add_argument("file")
    p_inspect.add_argument("--sheet", default=None)
    p_inspect.add_argument("--timeout", type=int, default=300, help="Timeout seconds for reading large .rds objects")
    p_inspect.add_argument("--out", default=None)
    p_inspect.set_defaults(func=cmd_inspect)

    p_task = sub.add_parser("make-task-dir", help="Create timestamped audit directory under 03_figures_work/")
    p_task.add_argument("--root", required=True)
    p_task.add_argument("--name", required=True)
    p_task.set_defaults(func=cmd_make_task_dir)

    p_audit = sub.add_parser("audit-env", help="Export exact Python/R version snapshot")
    p_audit.add_argument("--out", required=True)
    p_audit.add_argument("--lang", choices=["python", "r"], default="python")
    p_audit.set_defaults(func=cmd_audit_env)

    p_img = sub.add_parser("check-image", help="Verify generated PNG is non-empty and non-blank")
    p_img.add_argument("image")
    p_img.set_defaults(func=cmd_check_image)

    p_sc = sub.add_parser("shortcut", help="Create or refresh Desktop Shortcut for AgentFigureGallery")
    p_sc.add_argument("--gallery-dir", default=None)
    p_sc.add_argument("--port", type=int, default=8765)
    p_sc.set_defaults(func=cmd_shortcut)

    p_gal = sub.add_parser("gallery", help="Manage AgentFigureGallery sessions, bundles, and feedback")
    gal_sub = p_gal.add_subparsers(dest="gallery_cmd", required=True)
    gal_sub.add_parser("status")
    p_gs = gal_sub.add_parser("sessions"); p_gs.add_argument("--today", action="store_true"); p_gs.add_argument("--limit", type=int, default=20)
    p_go = gal_sub.add_parser("open"); p_go.add_argument("--plot-types", nargs="+", required=True); p_go.add_argument("--limit", type=int, default=50); p_go.add_argument("--port", type=int, default=8765)
    p_gb = gal_sub.add_parser("bundle"); p_gb.add_argument("--sessions", nargs="+", required=True); p_gb.add_argument("--out-dir", default=None)
    p_gf = gal_sub.add_parser("feedback"); p_gf.add_argument("--figure", required=True); p_gf.add_argument("--verdict", choices=["approve", "revise"], default="approve"); p_gf.add_argument("--notes", default=None)
    p_gal.set_defaults(func=cmd_gallery)

    p_doc = sub.add_parser("doctor", help="Run human-readable stack health check")
    p_doc.set_defaults(func=cmd_doctor)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
