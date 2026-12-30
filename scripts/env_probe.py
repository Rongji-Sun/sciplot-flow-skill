#!/usr/bin/env python3
"""
Zero-hardcoded-path environment probe for sciplot-flow-skill v1.0.0.
Detects:
  1. Persistent config (~/.sciplot-flow-skill/config.json)
  2. Best Python plotting command (SCIPLOT_PYTHON -> config -> conda sciplot -> local venv -> PATH)
     CRITICAL: Never calls Path.resolve() on venv python symlinks so Linux pyvenv.cfg stays intact.
  3. Optional R (Rscript + core plotting packages including ggrastr/ggrepel) — silently hidden if unavailable.
  4. AgentFigureGallery installation root, CLI path, figure pack status, and LIVING_STYLE_GUIDE.md (v0.2.0+).
  5. Available CJK fonts (to prevent Chinese tofu boxes in matplotlib/PDF).
  6. Proxy environment sanity check.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".sciplot-flow-skill"
CONFIG_FILE = CONFIG_DIR / "config.json"

CORE_PLOT_MODULES = [
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("openpyxl", "openpyxl"),
    ("matplotlib", "matplotlib"),
    ("seaborn", "seaborn"),
    ("scipy", "scipy"),
    ("statsmodels", "statsmodels"),
    ("statannotations", "statannotations"),
    ("scikit-learn", "sklearn"),
    ("adjustText", "adjustText"),
    ("Pillow", "PIL"),
    ("h5py", "h5py"),
]

ESSENTIAL_PLOT_MODULES = {"pandas", "numpy", "matplotlib", "seaborn", "scipy"}

CORE_R_PACKAGES = [
    "tidyverse", "readxl", "ggplot2", "ggpubr", "ggsci",
    "patchwork", "pheatmap", "rstatix", "svglite", "ggrepel", "ggrastr"
]


def load_config() -> dict[str, Any]:
    if CONFIG_FILE.is_file():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_config(updates: dict[str, Any]) -> dict[str, Any]:
    cfg = load_config()
    cfg.update({k: v for k, v in updates.items() if v is not None})
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cfg


def _abspath_no_symlink(p: str | Path) -> str:
    """Absolute path WITHOUT resolving symlinks (essential for Linux/macOS venv python)."""
    return os.path.abspath(os.path.expanduser(str(p)))


def _is_gallery_venv(path_str: str) -> bool:
    norm = path_str.replace("\\", "/").lower()
    return "agentfiguregallery/.venv" in norm


def find_conda_executable() -> str | None:
    found = shutil.which("conda")
    if found:
        return found
    home = Path.home()
    candidates = []
    if os.name == "nt":
        for base in [
            home / "miniconda3", home / "anaconda3", home / "miniforge3", home / "mambaforge",
            Path(os.environ.get("LOCALAPPDATA", "")) / "miniconda3",
            Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "miniconda3",
            Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "anaconda3",
        ]:
            candidates.extend([base / "condabin" / "conda.bat", base / "Scripts" / "conda.exe"])
    else:
        for base in [
            home / "miniconda3", home / "anaconda3", home / "miniforge3", home / "mambaforge",
            Path("/opt/conda"), Path("/opt/miniconda3"),
        ]:
            candidates.extend([base / "condabin" / "conda", base / "bin" / "conda"])
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def list_conda_envs(conda_bin: str | None = None) -> dict[str, str]:
    conda_bin = conda_bin or find_conda_executable()
    if not conda_bin:
        return {}
    try:
        res = subprocess.run([conda_bin, "env", "list", "--json"], capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and res.stdout.strip():
            return {Path(ep).name: ep for ep in json.loads(res.stdout).get("envs", [])}
    except Exception:
        pass
    return {}


def _probe_python_cmd(cmd_prefix: list[str]) -> dict[str, Any]:
    check_code = (
        "import importlib.util, json, sys, platform; "
        "mods = " + repr(CORE_PLOT_MODULES) + "; "
        "installed = [pkg for pkg, mod in mods if importlib.util.find_spec(mod) is not None]; "
        "missing = [pkg for pkg, mod in mods if importlib.util.find_spec(mod) is None]; "
        "print(json.dumps({'version': platform.python_version(), 'executable': sys.executable, "
        "'installed': installed, 'missing': missing}))"
    )
    try:
        res = subprocess.run([*cmd_prefix, "-c", check_code], capture_output=True, text=True, timeout=25)
        if res.returncode == 0:
            for ln in reversed(res.stdout.splitlines()):
                ln = ln.strip()
                if ln.startswith("{") and ln.endswith("}"):
                    info = json.loads(ln)
                    missing_essential = [m for m in ESSENTIAL_PLOT_MODULES if m not in set(info.get("installed", []))]
                    info["ok"] = True
                    info["ready_for_plotting"] = len(missing_essential) == 0
                    info["missing_essential"] = sorted(missing_essential)
                    return info
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": False, "error": "Failed to execute python probe"}


def probe_python_environments(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg if cfg is not None else load_config()
    candidates: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    def add_candidate(label: str, mode: str, cmd: list[str], priority: int) -> None:
        key = "|".join(cmd)
        if key in seen_keys:
            return
        seen_keys.add(key)
        candidates.append({"label": label, "mode": mode, "cmd": cmd, "priority": priority})

    env_py = os.environ.get("SCIPLOT_PYTHON", "").strip()
    if env_py and os.path.isfile(os.path.expanduser(env_py)):
        abs_py = _abspath_no_symlink(env_py)
        if not _is_gallery_venv(abs_py):
            add_candidate("SCIPLOT_PYTHON", "venv_envvar", [abs_py], 1)

    cfg_py = cfg.get("sciplot_python", "")
    cfg_conda = cfg.get("conda_env", "")
    conda_bin = find_conda_executable()
    if cfg_conda and conda_bin:
        add_candidate(f"conda:{cfg_conda} (config)", "conda_run", [conda_bin, "run", "--no-capture-output", "-n", cfg_conda, "python"], 2)
    if cfg_py and os.path.isfile(os.path.expanduser(cfg_py)):
        abs_py = _abspath_no_symlink(cfg_py)
        if not _is_gallery_venv(abs_py):
            add_candidate("sciplot_python (config)", "venv_config", [abs_py], 2)

    if conda_bin and "sciplot" in list_conda_envs(conda_bin):
        add_candidate("conda:sciplot", "conda_run", [conda_bin, "run", "--no-capture-output", "-n", "sciplot", "python"], 3)

    local_venv_py = CONFIG_DIR / ".venv" / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
    if local_venv_py.is_file():
        add_candidate("sciplot-flow-skill managed .venv", "venv_managed", [_abspath_no_symlink(local_venv_py)], 4)

    cur_py = _abspath_no_symlink(sys.executable)
    if not _is_gallery_venv(cur_py):
        add_candidate("current_python", "system", [cur_py], 5)

    for exe_name in ("python3", "python"):
        found = shutil.which(exe_name)
        if found:
            abs_found = _abspath_no_symlink(found)
            if not _is_gallery_venv(abs_found):
                add_candidate(f"PATH:{exe_name}", "system", [abs_found], 6)

    probed = [{**c, **_probe_python_cmd(c["cmd"])} for c in sorted(candidates, key=lambda x: x["priority"])]
    best = next((p for p in probed if p.get("ok") and p.get("ready_for_plotting")), None)
    if best is None:
        best = next((p for p in probed if p.get("ok")), None)
    return {"recommended": best, "candidates": probed, "conda_bin": conda_bin}


def find_rscript_executable() -> str | None:
    rscript = shutil.which("Rscript")
    if rscript:
        return rscript
    # Check R_HOME environment variable
    r_home = os.environ.get("R_HOME", "").strip()
    if r_home:
        cand = Path(os.path.expanduser(r_home)) / "bin" / ("Rscript.exe" if os.name == "nt" else "Rscript")
        if cand.is_file():
            return str(cand)
    if os.name == "nt":
        # Check Windows Registry (works even when installed to D:\Software\R without PATH)
        try:
            import winreg  # type: ignore
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for subkey in (r"SOFTWARE\R-core\R", r"SOFTWARE\R-core\R64"):
                    try:
                        with winreg.OpenKey(hive, subkey) as key:
                            inst_path, _ = winreg.QueryValueEx(key, "InstallPath")
                            cand = Path(inst_path) / "bin" / "Rscript.exe"
                            if cand.is_file():
                                return str(cand)
                    except OSError:
                        pass
        except Exception:
            pass
        # Fallback scan of standard & common custom install roots
        r_roots = [
            Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "R",
            Path("D:/Software/R"),
            Path("D:/R"),
            Path("E:/Software/R"),
            Path("C:/R"),
        ]
        for r_base in r_roots:
            if r_base.is_dir():
                for v in sorted(r_base.glob("R-*"), reverse=True):
                    cand = v / "bin" / "Rscript.exe"
                    if cand.is_file():
                        return str(cand)
    return None


def probe_r_environment() -> dict[str, Any]:
    rscript = find_rscript_executable()

    if not rscript:
        return {"available": False, "r_installed": False, "rscript_bin": None, "has_ggplot2": False}

    pkgs_r = "c(" + ",".join(f"'{p}'" for p in CORE_R_PACKAGES) + ")"
    expr = (
        f"pkgs <- {pkgs_r}; "
        "ok <- sapply(pkgs, requireNamespace, quietly=TRUE); "
        "cat(paste(R.version.string, paste(names(ok)[ok], collapse=','), paste(names(ok)[!ok], collapse=','), sep='||'))"
    )
    try:
        res = subprocess.run([rscript, "-e", expr], capture_output=True, text=True, timeout=20)
        if res.returncode == 0 and "||" in res.stdout:
            ver_str, inst_str, miss_str = res.stdout.strip().split("||", 2)
            installed = [x for x in inst_str.split(",") if x]
            missing = [x for x in miss_str.split(",") if x]
            has_ggplot2 = "ggplot2" in installed
            return {
                "available": has_ggplot2, "r_installed": True, "rscript_bin": rscript,
                "version": ver_str.strip(), "has_ggplot2": has_ggplot2,
                "installed_packages": installed, "missing_packages": missing,
            }
    except Exception:
        pass
    return {"available": False, "r_installed": True, "rscript_bin": rscript, "has_ggplot2": False}


def _looks_like_gallery_root(p: Path) -> bool:
    if not p.is_dir():
        return False
    return sum(1 for m in [p / "pyproject.toml", p / "skills" / "agent-figure-gallery", p / "manifests", p / "data"] if m.exists()) >= 2


def probe_gallery(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg if cfg is not None else load_config()
    gallery_root: Path | None = None
    cli_bin: str | None = None
    source = "not_found"

    env_root = os.environ.get("AGENT_FIGURE_GALLERY_ROOT", "").strip()
    if env_root and _looks_like_gallery_root(Path(env_root).expanduser()):
        gallery_root = Path(os.path.abspath(os.path.expanduser(env_root)))
        source = "env:AGENT_FIGURE_GALLERY_ROOT"

    if gallery_root is None and cfg.get("gallery_root"):
        p = Path(cfg["gallery_root"]).expanduser()
        if _looks_like_gallery_root(p):
            gallery_root = Path(os.path.abspath(str(p)))
            source = "config"

    found_cli = shutil.which("agentfiguregallery")
    if found_cli:
        cli_bin = _abspath_no_symlink(found_cli)
        if gallery_root is None:
            for parent in Path(cli_bin).parents:
                if _looks_like_gallery_root(parent):
                    gallery_root = parent
                    source = "inferred_from_PATH"
                    break

    if gallery_root is None:
        search_dirs: list[Path] = [
            Path.home() / "AgentFigureGallery", Path.home() / "AI_Tools" / "AgentFigureGallery",
            Path.cwd() / "AgentFigureGallery", Path.cwd().parent / "AgentFigureGallery",
        ]
        if os.name == "nt":
            for drive in ["D:", "E:", "C:", "F:"]:
                d = Path(f"{drive}/")
                if d.exists():
                    search_dirs.extend([d / "AgentFigureGallery", d / "AI_Tools" / "AgentFigureGallery"])
        for cand in search_dirs:
            if _looks_like_gallery_root(cand):
                gallery_root = Path(os.path.abspath(str(cand)))
                source = "auto_discovered"
                break

    if gallery_root and not cli_bin:
        venv_cli = gallery_root / ".venv" / ("Scripts" if os.name == "nt" else "bin") / ("agentfiguregallery.exe" if os.name == "nt" else "agentfiguregallery")
        if venv_cli.is_file():
            cli_bin = _abspath_no_symlink(venv_cli)

    doctor_ok, candidate_total, pack_status = False, None, "not_installed"
    if cli_bin and gallery_root:
        try:
            res = subprocess.run([cli_bin, "doctor"], cwd=str(gallery_root), capture_output=True, text=True, timeout=20)
            out = (res.stdout or "") + "\n" + (res.stderr or "")
            for ln in out.splitlines():
                if "candidate_total" in ln:
                    digits = "".join(ch for ch in ln.split("candidate_total", 1)[1] if ch.isdigit())
                    if digits:
                        candidate_total = int(digits)
            doctor_ok = res.returncode == 0
            pack_status = "full_public_ready" if (candidate_total and candidate_total >= 10000) else ("basic_or_partial" if doctor_ok else "needs_repair")
        except Exception:
            pack_status = "cli_error"
    elif gallery_root:
        pack_status = "missing_venv"

    living_guide = Path.home() / ".agentfiguregallery" / "LIVING_STYLE_GUIDE.md"
    return {
        "installed": gallery_root is not None and cli_bin is not None,
        "gallery_root": str(gallery_root) if gallery_root else None,
        "cli_bin": cli_bin,
        "source": source,
        "doctor_ok": doctor_ok,
        "candidate_total": candidate_total,
        "pack_status": pack_status,
        "living_style_guide": str(living_guide) if living_guide.is_file() else None,
    }


def probe_cjk_fonts(python_cmd: list[str] | None = None) -> dict[str, Any]:
    preferred = [
        "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Noto Sans SC",
        "Source Han Sans SC", "WenQuanYi Micro Hei", "WenQuanYi Zen Hei",
        "PingFang SC", "Hiragino Sans GB", "Heiti SC", "SimSun", "AR PL UMing CN",
    ]
    if not python_cmd:
        return {"has_cjk_font": False, "recommended_font": None, "available_cjk_fonts": []}
    code = (
        "import json, matplotlib.font_manager as fm; "
        "names = sorted({f.name for f in fm.fontManager.ttflist}); "
        f"pref = {preferred!r}; "
        "avail = [p for p in pref if p in names]; "
        "extra = [n for n in names if any(k in n.lower() for k in ['cjk', 'yahei', 'simhei', 'wenquanyi', 'pingfang', 'source han', 'noto sans sc']) and n not in avail]; "
        "print(json.dumps({'available': (avail + extra)[:10]}))"
    )
    try:
        res = subprocess.run([*python_cmd, "-c", code], capture_output=True, text=True, timeout=20)
        if res.returncode == 0:
            for ln in reversed(res.stdout.splitlines()):
                ln = ln.strip()
                if ln.startswith("{") and ln.endswith("}"):
                    avail = json.loads(ln).get("available", [])
                    return {"has_cjk_font": len(avail) > 0, "recommended_font": avail[0] if avail else None, "available_cjk_fonts": avail}
    except Exception:
        pass
    return {"has_cjk_font": False, "recommended_font": None, "available_cjk_fonts": []}


def probe_proxy_health() -> dict[str, Any]:
    warnings: list[str] = []
    proxy_vars = {}
    for k in ("http_proxy", "https_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        v = os.environ.get(k)
        if v:
            proxy_vars[k] = v
            low = v.lower()
            if k.lower() == "https_proxy" and low.startswith(("https://127.0.0.1", "https://localhost")):
                warnings.append(f"{k}={v} 使用了 https:// 协议头，本地代理端口通常只支持 http://，易触发 SSL 握手超时；建议改为 http://127.0.0.1:<端口>")
            if k.lower() == "all_proxy" and low.startswith("socks"):
                warnings.append(f"{k}={v} 为 SOCKS 代理，部分新建 .venv 或 Node/Harness 工具可能不支持，建议取消 all_proxy 改用 http_proxy/https_proxy")
    return {"has_proxy": len(proxy_vars) > 0, "proxy_vars": proxy_vars, "warnings": warnings}


def probe_all() -> dict[str, Any]:
    cfg = load_config()
    py_info = probe_python_environments(cfg)
    rec_py = py_info.get("recommended")
    rec_cmd = rec_py.get("cmd") if rec_py else None
    r_info = probe_r_environment()
    gallery_info = probe_gallery(cfg)
    cjk_info = probe_cjk_fonts(rec_cmd) if (rec_py and "matplotlib" in rec_py.get("installed", [])) else {
        "has_cjk_font": False, "recommended_font": None, "available_cjk_fonts": [],
    }
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "config_file": str(CONFIG_FILE),
        "config_exists": CONFIG_FILE.is_file(),
        "python": {
            "recommended_label": rec_py["label"] if rec_py else None,
            "recommended_mode": rec_py["mode"] if rec_py else None,
            "recommended_cmd": rec_cmd,
            "version": rec_py.get("version") if rec_py else None,
            "ready_for_plotting": rec_py.get("ready_for_plotting", False) if rec_py else False,
            "missing_packages": rec_py.get("missing", []) if rec_py else [],
            "missing_essential": rec_py.get("missing_essential", []) if rec_py else [],
            "conda_bin": py_info.get("conda_bin"),
            "candidate_count": len(py_info.get("candidates", [])),
        },
        "r": r_info,
        "gallery": gallery_info,
        "cjk_fonts": cjk_info,
        "proxy": probe_proxy_health(),
    }


if __name__ == "__main__":
    print(json.dumps(probe_all(), ensure_ascii=False, indent=2))
