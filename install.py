#!/usr/bin/env python3
"""
sciplot-flow-skill v1.0.0 Cross-Platform Installer & Environment Configurator

Designed for researchers with basic Python/R environment familiarity (and AI-assisted setup via DeepSeek Harness):
  - Zero hardcoded paths: optional AgentFigureGallery setup (full pack / lite pack / local existing directory / skip),
    auto-detects existing installations, suggests OS-safe default, or accepts drag-and-drop path.
  - VPN / proxy-aware mirror routing: detects env proxies, OS system proxies (Windows Registry / macOS), and TUN-mode VPNs via live
    connectivity probing, plus automatic pip/CRAN fallback between Tsinghua mirror and official PyPI/CRAN.
  - Graceful offline fallback: if GitHub/PyPI is unreachable during AgentFigureGallery installation, skips cleanly without aborting setup.
  - Full 16,341-figure pack support: official Hugging Face -> dynamic hf-mirror.com manifest URL rewrite -> GitHub API fallback,
    plus automatic offline directory `.venv` repair.
  - One-click Python plotting packages (Conda `sciplot` or isolated `~/.sciplot-flow-skill/.venv`, with automatic venv fallback on Conda timeout).
  - One-click R plotting packages (`scripts/install_r_packages.R`) when R is installed (supports `--install-r-pkgs` / `--skip-r-pkgs`).
  - Optional OS-native Desktop Shortcut bound to the user's ACTUAL gallery directory.
  - Non-interactive `-y` mode so AI Agents (DeepSeek Harness / Claude Code) can run it without hanging on `input()`.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(os.path.abspath(os.path.dirname(__file__)))
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from env_probe import (
    CONFIG_DIR,
    CONFIG_FILE,
    find_conda_executable,
    list_conda_envs,
    probe_gallery,
    probe_proxy_health,
    probe_python_environments,
    probe_r_environment,
    save_config,
)

TSINGHUA_PYPI = "https://pypi.tuna.tsinghua.edu.cn/simple"
TSINGHUA_PYPI_PROBE = "https://pypi.tuna.tsinghua.edu.cn/simple/pip/"
OFFICIAL_PYPI_PROBE = "https://pypi.org/simple/pip/"
TSINGHUA_CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"
OFFICIAL_CRAN = "https://cloud.r-project.org/"
DOMESTIC_NO_PROXY_HOSTS = "pypi.tuna.tsinghua.edu.cn,mirrors.tuna.tsinghua.edu.cn,hf-mirror.com"
HF_OFFICIAL_MANIFEST = "https://huggingface.co/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json"
HF_MIRROR_MANIFEST = "https://hf-mirror.com/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json"
GALLERY_GIT_URL = "https://github.com/Dsadd4/AgentFigureGallery.git"

SKILL_COPY_ITEMS = [
    "SKILL.md",
    "README.md",
    "README_EN.md",
    "LICENSE",
    "install.py",
    "requirements-plot.txt",
    "references",
    "scripts",
    "examples",
]


def _is_ascii_no_space(s: str) -> bool:
    return all(ord(c) < 128 for c in s) and (" " not in s)


def _strip_quotes(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        s = s[1:-1].strip()
    return s


def suggest_default_gallery_dir() -> Path:
    home = Path.home()
    if os.name == "nt":
        if Path("D:/").exists():
            return Path("D:/AgentFigureGallery")
        if _is_ascii_no_space(str(home)):
            return home / "AgentFigureGallery"
        return Path("C:/AgentFigureGallery")
    return home / "AgentFigureGallery"


def prompt_str(msg: str, default: str, non_interactive: bool = False) -> str:
    if non_interactive:
        print(f"{msg} [default: {default}] -> auto-selected default")
        return default
    ans = input(f"{msg}\n  [Press Enter for default: {default}, or paste/drag a path]: ").strip()
    return _strip_quotes(ans) if ans else default


def prompt_yes_no(msg: str, default: bool = True, non_interactive: bool = False) -> bool:
    hint = "Y/n" if default else "y/N"
    if non_interactive:
        print(f"{msg} ({hint}) -> auto-selected {'Y' if default else 'N'}")
        return default
    ans = input(f"{msg} ({hint}): ").strip().lower()
    if not ans:
        return default
    return ans in {"y", "yes", "1", "true"}


def prompt_choice(msg: str, options: list[tuple[str, str]], default: str = "1") -> str:
    print(msg)
    valid_keys = {k for k, _ in options}
    for key, label in options:
        print(f"    [{key}] {label}")
    keys_hint = "/".join(k for k, _ in options)
    while True:
        ans = input(f"  Enter choice [{keys_hint}] (Press Enter for default {default}): ").strip()
        if not ans:
            return default
        if ans in valid_keys:
            return ans
        print(f"  [Info] Invalid input `{ans}`. Please enter one of: {keys_hint}.")


def set_user_env_var(name: str, value: str, append_path: bool = False) -> None:
    if os.name == "nt":
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
                if append_path:
                    try:
                        old_val, reg_type = winreg.QueryValueEx(key, name)
                    except FileNotFoundError:
                        old_val, reg_type = "", winreg.REG_EXPAND_SZ
                    parts = [p for p in old_val.split(";") if p]
                    if value.lower() not in [p.lower() for p in parts]:
                        new_val = (old_val.rstrip(";") + ";" + value) if old_val else value
                        winreg.SetValueEx(key, name, 0, reg_type, new_val)
                else:
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
            os.environ[name] = (
                (os.environ.get(name, "") + ";" + value)
                if (append_path and value not in os.environ.get(name, ""))
                else value
            )
            return
        except Exception as exc:
            print(f"  [Info] Permission restricted when writing Windows env var {name} ({exc}); saved fallback to {CONFIG_FILE}.")
            return

    rc_files = [Path.home() / ".bashrc"]
    zshrc = Path.home() / ".zshrc"
    if zshrc.exists():
        rc_files.append(zshrc)

    line = f'export PATH="{value}:$PATH"' if append_path else f'export {name}="{value}"'
    marker = f"# sciplot-flow-skill:{name}"
    for rc in rc_files:
        try:
            existing = rc.read_text(encoding="utf-8") if rc.exists() else ""
            if line not in existing:
                with rc.open("a", encoding="utf-8") as f:
                    if existing and not existing.endswith("\n"):
                        f.write("\n")
                    f.write(f"{marker}\n{line}\n")
        except Exception:
            pass
    if append_path:
        os.environ["PATH"] = f"{value}{os.pathsep}{os.environ.get('PATH', '')}"
    else:
        os.environ[name] = value


def get_desktop_dir() -> Path:
    home = Path.home()
    if os.name == "nt":
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw, _ = winreg.QueryValueEx(key, "Desktop")
                p = Path(os.path.expandvars(raw))
                if p.is_dir():
                    return p
        except Exception:
            pass
        return home / "Desktop"

    if shutil.which("xdg-user-dir"):
        try:
            res = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5)
            p = Path(res.stdout.strip())
            if p.is_dir():
                return p
        except Exception:
            pass
    for cand in (home / "Desktop", home / "桌面"):
        if cand.is_dir():
            return cand
    return home / "Desktop"


def create_desktop_shortcut(gallery_root: Path, port: int = 8765) -> Path | None:
    desktop = get_desktop_dir()
    desktop.mkdir(parents=True, exist_ok=True)
    g_root_str = os.path.abspath(str(gallery_root))

    if os.name == "nt":
        bat_path = desktop / "Open SciPlot Gallery.bat"
        cli_exe = os.path.join(g_root_str, ".venv", "Scripts", "agentfiguregallery.exe")
        bat_content = f"""@echo off
chcp 65001 >nul
title AgentFigureGallery - Scientific Figure Reference Gallery
cd /d "{g_root_str}"
if not exist "{cli_exe}" (
    echo [ERROR] Gallery executable not found: {cli_exe}
    echo Please re-run sciplot-flow-skill install.py to repair.
    pause
    exit /b 1
)
if not exist "outputs\\reference_sessions" (
    echo [First Launch] Initializing default gallery session...
    "{cli_exe}" gallery --plot-type box_violin_distribution --limit 50
)
echo [Launch] Opening local scientific figure gallery at http://127.0.0.1:{port}/ ...
start "" /b cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:{port}/"
"{cli_exe}" serve --host 127.0.0.1 --port {port}
pause
"""
        bat_path.write_text(bat_content, encoding="utf-8", newline="\r\n")
        return bat_path

    if platform.system() == "Darwin":
        cmd_path = desktop / "Open SciPlot Gallery.command"
        cli_bin = os.path.join(g_root_str, ".venv", "bin", "agentfiguregallery")
        sh_content = f"""#!/usr/bin/env bash
cd "{g_root_str}" || exit 1
if [ ! -d "outputs/reference_sessions" ]; then
    "{cli_bin}" gallery --plot-type box_violin_distribution --limit 50
fi
(sleep 2 && open "http://127.0.0.1:{port}/") &
"{cli_bin}" serve --host 127.0.0.1 --port {port}
"""
        cmd_path.write_text(sh_content, encoding="utf-8", newline="\n")
        cmd_path.chmod(cmd_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return cmd_path

    local_bin = Path.home() / ".local" / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    launcher_sh = local_bin / "open-figure-gallery.sh"
    cli_bin = os.path.join(g_root_str, ".venv", "bin", "agentfiguregallery")
    sh_content = f"""#!/usr/bin/env bash
cd "{g_root_str}" || exit 1
if [ ! -d "outputs/reference_sessions" ] || [ -z "$(ls -A outputs/reference_sessions 2>/dev/null)" ]; then
    "{cli_bin}" gallery --plot-type box_violin_distribution --limit 50
fi
if command -v xdg-open >/dev/null 2>&1; then
    (sleep 2 && xdg-open "http://127.0.0.1:{port}/" >/dev/null 2>&1) &
fi
"{cli_bin}" serve --host 127.0.0.1 --port {port}
"""
    launcher_sh.write_text(sh_content, encoding="utf-8", newline="\n")
    launcher_sh.chmod(launcher_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    desktop_entry = f"""[Desktop Entry]
Type=Application
Name=Open SciPlot Gallery (AgentFigureGallery)
Comment=Launch local scientific figure reference gallery
Exec={launcher_sh}
Icon=applications-graphics
Terminal=true
Categories=Science;Graphics;
"""
    desktop_file = desktop / "Open-SciPlot-Gallery.desktop"
    desktop_file.write_text(desktop_entry, encoding="utf-8", newline="\n")
    desktop_file.chmod(desktop_file.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    app_dir = Path.home() / ".local" / "share" / "applications"
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "agent-figure-gallery.desktop").write_text(desktop_entry, encoding="utf-8", newline="\n")
    return desktop_file


def _copy_skill_files(dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Thumbs.db", ".venv")
    for item_name in SKILL_COPY_ITEMS:
        src = REPO_ROOT / item_name
        if not src.exists():
            continue
        target = dst / item_name
        if src.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(src, target, ignore=ignore)
        else:
            shutil.copy2(src, target)


def resolve_skill_targets(target_mode: str, custom_dir: str | None) -> list[Path]:
    home = Path.home()
    if custom_dir:
        return [Path(os.path.abspath(os.path.expanduser(custom_dir)))]
    if target_mode == "dsh":
        return [home / ".dsh" / "skills"]
    if target_mode == "agents":
        return [home / ".agents" / "skills"]
    if target_mode == "claude":
        return [home / ".claude" / "skills"]
    if target_mode == "both":
        return [home / ".dsh" / "skills", home / ".agents" / "skills"]
    return [home / ".dsh" / "skills"]


def _probe_url_latency(url: str, bypass_proxy: bool = False, timeout: float = 4.0) -> tuple[bool, float]:
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "sciplot-flow-skill/1.0.0"})
        opener = (
            urllib.request.build_opener(urllib.request.ProxyHandler({}))
            if bypass_proxy
            else urllib.request.build_opener()
        )
        with opener.open(req, timeout=timeout) as resp:
            ok = 200 <= getattr(resp, "status", 200) < 400
            return ok, time.monotonic() - t0
    except Exception:
        return False, time.monotonic() - t0


def _detect_system_or_env_proxy(proxy_info: dict) -> bool:
    if proxy_info.get("has_proxy"):
        return True
    try:
        proxies = urllib.request.getproxies()
        return any(bool(v) for k, v in proxies.items() if k.lower() in {"http", "https", "all"})
    except Exception:
        return False


def decide_use_mirror(args: argparse.Namespace, proxy_info: dict) -> bool:
    if args.no_mirror:
        print("[Network] --no-mirror specified: preferring official PyPI/CRAN (auto-fallback to Tsinghua mirror on failure).")
        return False
    if args.mirror:
        print("[Network] --mirror specified: preferring Tsinghua mirror (auto-fallback to official PyPI/CRAN on failure).")
        return True

    has_proxy = _detect_system_or_env_proxy(proxy_info)
    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_official = pool.submit(_probe_url_latency, OFFICIAL_PYPI_PROBE, False, 4.0)
        fut_tuna = pool.submit(_probe_url_latency, TSINGHUA_PYPI_PROBE, True, 4.0)
        ok_official, t_official = fut_official.result()
        ok_tuna, t_tuna = fut_tuna.result()

    if has_proxy and ok_official:
        print(f"[Network] Proxy detected and official PyPI is reachable ({t_official:.2f}s): preferring official sources.")
        return False
    if ok_official and not ok_tuna:
        print(f"[Network] Official PyPI is reachable ({t_official:.2f}s) while Tsinghua mirror is unreachable (global VPN/TUN likely): using official sources.")
        return False
    if ok_tuna and not ok_official:
        print(f"[Network] Tsinghua mirror is reachable ({t_tuna:.2f}s): preferring Tsinghua mirror.")
        return True
    if ok_official and ok_tuna:
        if has_proxy or (t_official + 0.15 < t_tuna):
            print(f"[Network] Official PyPI ({t_official:.2f}s) is faster than Tsinghua mirror ({t_tuna:.2f}s): preferring official sources.")
            return False
        print(f"[Network] Tsinghua mirror is faster ({t_tuna:.2f}s vs official {t_official:.2f}s): preferring Tsinghua mirror.")
        return True

    if has_proxy:
        print("[Network] Proxy configured: defaulting to official sources (auto-fallback to Tsinghua mirror on failure).")
        return False
    print("[Network] Connectivity probe timed out: defaulting to Tsinghua mirror (auto-fallback to official sources on failure).")
    return True


def _pip_env_and_args(use_mirror: bool) -> tuple[dict[str, str], list[str]]:
    env = os.environ.copy()
    if use_mirror:
        for k in ("http_proxy", "https_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
            env.pop(k, None)
        existing_no_proxy = env.get("NO_PROXY") or env.get("no_proxy") or ""
        merged_no_proxy = f"{existing_no_proxy},{DOMESTIC_NO_PROXY_HOSTS}" if existing_no_proxy else DOMESTIC_NO_PROXY_HOSTS
        env["NO_PROXY"] = merged_no_proxy
        env["no_proxy"] = merged_no_proxy
        return env, ["-i", TSINGHUA_PYPI, "--trusted-host", "pypi.tuna.tsinghua.edu.cn"]
    return env, []


def _run_pip_with_fallback(
    base_cmd: list[str],
    pip_tail_args: list[str],
    use_mirror: bool,
    cwd: Path | None = None,
    check: bool = True,
) -> bool:
    """Run pip with primary source, and automatically retry with the alternate source on failure."""
    order = [True, False] if use_mirror else [False, True]
    last_rc = 1
    for idx, try_mirror in enumerate(order):
        label = "Tsinghua mirror" if try_mirror else "official PyPI"
        env, pip_args = _pip_env_and_args(try_mirror)
        if idx == 1:
            print(f"  [Fallback] Primary source failed; automatically retrying via {label}...")
        cmd = [*base_cmd, *pip_tail_args, *pip_args]
        res = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env)
        last_rc = res.returncode
        if last_rc == 0:
            return True
    if check:
        raise subprocess.CalledProcessError(last_rc, base_cmd + pip_tail_args)
    return False


def _prepare_hf_mirror_manifest(gallery_root: Path) -> Path | None:
    """Download resource_manifest.json from hf-mirror and rewrite internal huggingface.co URLs."""
    try:
        req = urllib.request.Request(HF_MIRROR_MANIFEST, headers={"User-Agent": "sciplot-flow-skill/1.0.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8")
        rewritten = raw.replace("https://huggingface.co/", "https://hf-mirror.com/")
        json.loads(rewritten)
        out_manifest = gallery_root / "manifests" / "resource_manifest.hf-mirror.local.json"
        out_manifest.parent.mkdir(parents=True, exist_ok=True)
        out_manifest.write_text(rewritten, encoding="utf-8", newline="\n")
        return out_manifest
    except Exception as exc:
        print(f"  [Info] Failed to generate local hf-mirror manifest ({exc}); skipping this channel.")
        return None


def setup_agent_figure_gallery(args: argparse.Namespace, skill_targets: list[Path], use_mirror: bool) -> Path | None:
    print("\n" + "=" * 64)
    print("  [Step 2/5] Configure AgentFigureGallery (Optional Reference Gallery)")
    print("=" * 64)

    existing = probe_gallery()
    gallery_root: Path | None = None
    skip_full_pack = bool(args.skip_full_pack)
    local_only_mode = False

    if args.gallery_dir:
        gallery_root = Path(os.path.abspath(os.path.expanduser(_strip_quotes(args.gallery_dir))))
    elif args.yes:
        if existing.get("gallery_root"):
            print(f"  [Auto-Detect] Found existing AgentFigureGallery: {existing['gallery_root']}")
            gallery_root = Path(existing["gallery_root"])
        else:
            default_dir = str(suggest_default_gallery_dir())
            print(f"  [Non-Interactive] Using default gallery path: {default_dir}")
            gallery_root = Path(os.path.abspath(os.path.expanduser(default_dir)))
    else:
        if existing.get("gallery_root"):
            print(f"  [Auto-Detect] Found existing AgentFigureGallery: {existing['gallery_root']}")
            print(f"                Status: {existing['pack_status']} (candidates: {existing['candidate_total']})")
            choice = prompt_choice(
                "\n  Choose how to configure AgentFigureGallery:",
                [
                    ("1", "Use detected local gallery directory (Recommended)"),
                    ("2", "Specify another existing directory, or install full gallery (16,341 figures) to a new path"),
                    ("3", "Install lite gallery to a new path (framework + built-in demos only, skips 1.87 GB pack)"),
                    ("4", "Skip gallery and desktop shortcut for now (re-run install.py anytime to add later)"),
                ],
                default="1",
            )
            if choice == "1":
                gallery_root = Path(existing["gallery_root"])
            elif choice == "4":
                print("  [Skipped] Skipped AgentFigureGallery and desktop shortcut setup.")
                return None
            elif choice == "3":
                skip_full_pack = True
                default_dir = str(suggest_default_gallery_dir())
                chosen = prompt_str("  Confirm install path for lite AgentFigureGallery", default_dir, non_interactive=False)
                gallery_root = Path(os.path.abspath(os.path.expanduser(chosen)))
            else:
                default_dir = str(suggest_default_gallery_dir())
                chosen = prompt_str("  Confirm new or existing AgentFigureGallery path", default_dir, non_interactive=False)
                gallery_root = Path(os.path.abspath(os.path.expanduser(chosen)))
        else:
            choice = prompt_choice(
                "\n  Choose how to configure AgentFigureGallery:",
                [
                    ("1", "Install full gallery online (clone + 16,341 figures, ~1.87 GB; reserve 4-5 GB disk space)"),
                    ("2", "Install lite gallery online (framework + built-in demos only; keeps desktop shortcut)"),
                    ("3", "Link an existing or offline-copied local gallery directory (auto-repairs .venv)"),
                    ("4", "Skip gallery for now (recommended if offline; re-run install.py anytime to add later)"),
                ],
                default="1",
            )
            if choice == "4":
                print("  [Skipped] Skipped AgentFigureGallery and desktop shortcut setup.")
                return None
            if choice == "3":
                local_only_mode = True
                raw_path = input("  Paste or drag your existing/offline AgentFigureGallery directory path (Enter to skip): ").strip()
                cleaned = _strip_quotes(raw_path)
                if not cleaned:
                    print("  [Skipped] No path entered; skipped AgentFigureGallery setup.")
                    return None
                gallery_root = Path(os.path.abspath(os.path.expanduser(cleaned)))
            elif choice == "2":
                skip_full_pack = True
                default_dir = str(suggest_default_gallery_dir())
                chosen = prompt_str("  Confirm install path for lite AgentFigureGallery", default_dir, non_interactive=False)
                gallery_root = Path(os.path.abspath(os.path.expanduser(chosen)))
            else:
                default_dir = str(suggest_default_gallery_dir())
                chosen = prompt_str("  Confirm AgentFigureGallery install path", default_dir, non_interactive=False)
                gallery_root = Path(os.path.abspath(os.path.expanduser(chosen)))

    if not _is_ascii_no_space(str(gallery_root)):
        print(f"  [Warning] Path contains non-ASCII characters or spaces ({gallery_root}); ASCII paths without spaces are recommended.")

    if not (gallery_root / "pyproject.toml").is_file():
        if local_only_mode:
            print(f"  [Skipped] pyproject.toml not found in {gallery_root}; skipping gallery setup and continuing.")
            return None
        if not shutil.which("git"):
            print("  [Skipped] git not found; cannot clone AgentFigureGallery. Skipping gallery setup and continuing.")
            return None
        try:
            gallery_root.parent.mkdir(parents=True, exist_ok=True)
            print(f"  [Clone] Cloning {GALLERY_GIT_URL} into {gallery_root} ...")
            res = subprocess.run(["git", "clone", GALLERY_GIT_URL, str(gallery_root)])
            if res.returncode != 0 or not (gallery_root / "pyproject.toml").is_file():
                print("  [Skipped] Failed to clone AgentFigureGallery from GitHub (offline or proxy issue). Skipping gallery and continuing.")
                return None
        except Exception as exc:
            print(f"  [Skipped] Error cloning AgentFigureGallery ({exc}); skipping gallery and continuing.")
            return None

    venv_dir = gallery_root / ".venv"
    venv_py = venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
    venv_cli = venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("agentfiguregallery.exe" if os.name == "nt" else "agentfiguregallery")

    venv_healthy = False
    if venv_cli.is_file():
        try:
            venv_healthy = subprocess.run([str(venv_cli), "--help"], cwd=str(gallery_root), capture_output=True, timeout=15).returncode == 0
        except Exception:
            venv_healthy = False

    if not venv_healthy:
        try:
            if venv_dir.exists():
                print("  [Repair] Detected broken or cross-machine .venv; rebuilding virtual environment in-place...")
                shutil.rmtree(venv_dir, ignore_errors=True)
            else:
                print("  [Env] Creating isolated .venv for AgentFigureGallery...")
            res_venv = subprocess.run([sys.executable, "-m", "venv", str(venv_dir)])
            if res_venv.returncode != 0 or not venv_py.is_file():
                print("  [Skipped] Failed to create AgentFigureGallery .venv; skipping gallery and continuing.")
                return None
            print(f"  [Install] Installing agentfiguregallery (primary: {'Tsinghua mirror' if use_mirror else 'official PyPI'}, auto-fallback enabled)...")
            ok_pip = _run_pip_with_fallback([str(venv_py), "-m", "pip", "install"], ["-e", "."], use_mirror, cwd=gallery_root, check=False)
            if not ok_pip or not venv_cli.is_file():
                print("  [Skipped] Failed to install agentfiguregallery dependencies (network issue); skipping gallery and continuing.")
                return None
        except Exception as exc:
            print(f"  [Skipped] Failed to configure AgentFigureGallery environment ({exc}); skipping gallery and continuing.")
            return None

    src_afg_skill = gallery_root / "skills" / "agent-figure-gallery"
    if src_afg_skill.is_dir():
        for t_root in skill_targets:
            try:
                t_root.mkdir(parents=True, exist_ok=True)
                dst_afg = t_root / "agent-figure-gallery"
                if dst_afg.is_symlink():
                    dst_afg.unlink()
                elif dst_afg.exists():
                    shutil.rmtree(dst_afg)
                shutil.copytree(src_afg_skill, dst_afg)
                print(f"  [Mount] Synced agent-figure-gallery skill to {dst_afg}")
            except Exception as exc:
                print(f"  [Info] Could not mount agent-figure-gallery skill to {t_root} ({exc}); skipped.")

    set_user_env_var("AGENT_FIGURE_GALLERY_ROOT", str(gallery_root), append_path=False)
    set_user_env_var("PATH", str(venv_cli.parent), append_path=True)
    save_config({"gallery_root": str(gallery_root), "gallery_cli": str(venv_cli)})

    status_now = probe_gallery({"gallery_root": str(gallery_root)})
    if status_now.get("pack_status") == "full_public_ready":
        print(f"  [OK] Full public gallery is already ready ({status_now['candidate_total']} figures); skipping download.")
    elif skip_full_pack:
        print("  [OK] Lite AgentFigureGallery is ready (skipped 16,341-figure pack; re-run install.py anytime to upgrade).")
    else:
        print("\n  [Full Pack] Ready to sync 16,341 open reference figures (~1.87 GB; reserve 4-5 GB disk space)")
        if prompt_yes_no("  Sync the full 16,341-figure pack now?", default=True, non_interactive=args.yes):
            synced = False
            order = ["hf_mirror", "hf_official", "github_api"] if args.hf_mirror else ["hf_official", "hf_mirror", "github_api"]
            for ch in order:
                try:
                    if ch == "hf_official":
                        print("  [Channel 1] Trying official Hugging Face...")
                        res = subprocess.run([str(venv_cli), "setup", "--pack", "full-public", "--manifest-url", HF_OFFICIAL_MANIFEST], cwd=str(gallery_root))
                        if res.returncode == 0:
                            synced = True
                            break
                    elif ch == "hf_mirror":
                        print("  [Channel 2] Trying Hugging Face mirror (hf-mirror.com with dynamic manifest rewrite)...")
                        local_manifest = _prepare_hf_mirror_manifest(gallery_root)
                        if local_manifest:
                            env_hf = {**os.environ, "HF_ENDPOINT": "https://hf-mirror.com"}
                            res = subprocess.run([str(venv_cli), "setup", "--pack", "full-public", "--manifest", str(local_manifest)], cwd=str(gallery_root), env=env_hf)
                            if res.returncode == 0:
                                synced = True
                                break
                    elif ch == "github_api":
                        print("  [Channel 3] Trying GitHub API fallback manifest...")
                        res = subprocess.run([str(venv_cli), "setup", "--pack", "full-public", "--manifest", "manifests/resource_manifest.github-api.json"], cwd=str(gallery_root))
                        if res.returncode == 0:
                            synced = True
                            break
                except Exception as exc:
                    print(f"  [Info] Channel error ({exc}).")
                print("  [Switch] Channel did not complete; trying next channel...")

            if not synced:
                print("  [Skipped] Full pack sync did not complete; keeping lite gallery and continuing (re-run install.py later to retry).")

    sessions_dir = gallery_root / "outputs" / "reference_sessions"
    if not sessions_dir.is_dir() or not any(sessions_dir.iterdir()):
        try:
            subprocess.run([str(venv_cli), "gallery", "--plot-type", "box_violin_distribution", "--limit", "50"], cwd=str(gallery_root), capture_output=True)
        except Exception:
            pass

    print("\n" + "=" * 64)
    print("  [Step 3/5] Create One-Click Desktop Shortcut (Optional)")
    print("=" * 64)
    if not args.no_shortcut and prompt_yes_no("  Create an 'Open SciPlot Gallery' shortcut on your Desktop?", default=True, non_interactive=args.yes):
        try:
            shortcut = create_desktop_shortcut(gallery_root)
            if shortcut:
                print(f"  [OK] Desktop shortcut created: {shortcut} (bound to: {gallery_root})")
        except Exception as exc:
            print(f"  [Info] Failed to create desktop shortcut ({exc}); skipped.")

    return gallery_root


def _install_into_managed_venv(req_file: Path, use_mirror: bool) -> None:
    venv_dir = CONFIG_DIR / ".venv"
    venv_py = venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
    if not venv_dir.exists():
        print(f"  [Python] Creating isolated plotting venv: {venv_dir}")
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
    abs_venv_py = os.path.abspath(str(venv_py))
    _run_pip_with_fallback([abs_venv_py, "-m", "pip", "install"], ["--upgrade", "pip"], use_mirror, check=False)
    _run_pip_with_fallback([abs_venv_py, "-m", "pip", "install"], ["-r", str(req_file)], use_mirror, check=True)
    set_user_env_var("SCIPLOT_PYTHON", abs_venv_py, append_path=False)
    save_config({"sciplot_python": abs_venv_py})
    print(f"  [OK] Isolated plotting venv ready: {abs_venv_py}")


def setup_python_and_r_packages(args: argparse.Namespace, use_mirror: bool) -> None:
    print("\n" + "=" * 64)
    print("  [Step 4/5] Configure Python Plotting Env & Optional R Packages")
    print("=" * 64)

    # --- 4A: Python plotting packages ---
    py_probe = probe_python_environments()
    rec = py_probe.get("recommended")
    req_file = REPO_ROOT / "requirements-plot.txt"

    if rec and rec.get("ready_for_plotting") and not rec.get("missing") and rec.get("mode") in {"venv_envvar", "conda_run", "venv_managed", "venv_config"}:
        print(f"  [OK] Python plotting environment already ready: {rec['label']} (Python {rec['version']})")
        if rec["mode"] == "conda_run":
            save_config({"conda_env": "sciplot"})
        elif rec["cmd"]:
            save_config({"sciplot_python": rec["cmd"][0]})
    else:
        conda_bin = find_conda_executable()
        conda_envs = list_conda_envs(conda_bin) if conda_bin else {}
        if conda_bin and "sciplot" in conda_envs:
            print(f"  [Python] Found existing Conda env `sciplot`; installing plotting packages (primary: {'Tsinghua mirror' if use_mirror else 'official PyPI'})...")
            _run_pip_with_fallback(
                [conda_bin, "run", "--no-capture-output", "-n", "sciplot", "python", "-m", "pip", "install"],
                ["-r", str(req_file)],
                use_mirror,
                check=True,
            )
            save_config({"conda_env": "sciplot"})
            print("  [OK] Conda `sciplot` plotting dependencies ready.")
        else:
            default_conda = bool(conda_bin) and (not args.use_venv)
            use_conda = False
            if conda_bin and not args.use_venv:
                use_conda = prompt_yes_no(
                    "  Miniconda/Conda detected. Create a Conda `sciplot` (Python 3.11) env? (Choose N to use a lightweight local venv)",
                    default=default_conda,
                    non_interactive=args.yes,
                )
            if use_conda and conda_bin:
                print("  [Python] Creating Conda `sciplot` environment (Python 3.11)...")
                res_create = subprocess.run([conda_bin, "create", "-n", "sciplot", "python=3.11", "-y"])
                if res_create.returncode == 0:
                    _run_pip_with_fallback(
                        [conda_bin, "run", "--no-capture-output", "-n", "sciplot", "python", "-m", "pip", "install"],
                        ["-r", str(req_file)],
                        use_mirror,
                        check=True,
                    )
                    save_config({"conda_env": "sciplot"})
                    print("  [OK] Conda `sciplot` plotting environment ready.")
                else:
                    print("\n  [Warning] Conda failed or timed out while creating `sciplot` (common cause: proxy conflicting with .condarc mirrors).")
                    print("            To use Conda manually, run:")
                    print("              conda create -n sciplot python=3.11 -c conda-forge --override-channels -y")
                    print("            Falling back automatically to lightweight venv (~/.sciplot-flow-skill/.venv)...")
                    _install_into_managed_venv(req_file, use_mirror)
            else:
                _install_into_managed_venv(req_file, use_mirror)

    # --- 4B: Optional R one-click plotting packages ---
    r_info = probe_r_environment()
    if r_info.get("r_installed") and r_info.get("rscript_bin"):
        miss_r = r_info.get("missing_packages", [])
        if not miss_r and r_info.get("has_ggplot2"):
            print(f"  [OK] R plotting environment ({r_info.get('version')}) has all core plotting packages ready!")
        elif args.skip_r_pkgs:
            print("  [R] Skipped R plotting packages via --skip-r-pkgs (run `Rscript scripts/install_r_packages.R` anytime later).")
        else:
            print(f"  [R] Local R detected ({r_info.get('version', 'Rscript')}); missing packages: {', '.join(miss_r) or 'core plotting suite'}")
            do_r = args.install_r_pkgs or prompt_yes_no(
                "  Install core R scientific plotting packages now (ggplot2/ggpubr/patchwork/pheatmap/ggrastr, etc.)?",
                default=True,
                non_interactive=args.yes,
            )
            if do_r:
                r_script = REPO_ROOT / "scripts" / "install_r_packages.R"
                if args.r_mirror:
                    r_mirrors = [args.r_mirror]
                elif use_mirror:
                    r_mirrors = [TSINGHUA_CRAN, OFFICIAL_CRAN]
                else:
                    r_mirrors = [OFFICIAL_CRAN, TSINGHUA_CRAN]

                res_r_ok = False
                for idx, mirror_url in enumerate(r_mirrors):
                    if idx == 1:
                        print(f"  [Fallback] Current CRAN mirror did not fully succeed; retrying with {mirror_url}...")
                    r_cmd = [r_info["rscript_bin"], str(r_script), "--mirror", mirror_url]
                    if args.r_bioc:
                        r_cmd.append("--bioc")
                    res_r = subprocess.run(r_cmd)
                    if res_r.returncode == 0:
                        res_r_ok = True
                        break
                if not res_r_ok:
                    print("  [Info] Some R packages did not finish compiling. Install missing system dev libraries and re-run `Rscript scripts/install_r_packages.R`.")
    else:
        print("  [R] Local R not found (optional: R options will be hidden and Python will be used; to add R later, see README.md).")


def setup_grill_me(args: argparse.Namespace) -> None:
    print("\n" + "=" * 64)
    print("  [Step 5/5] Optional: Install `grill-me` Interactive Plugin")
    print("=" * 64)
    dsh_bin = shutil.which("dsh")
    if dsh_bin:
        if prompt_yes_no("  DeepSeek Harness (dsh) detected. Install `dsh-grill-me` now?", default=True, non_interactive=args.yes):
            res = subprocess.run([dsh_bin, "plugin", "install", "dsh-grill-me"])
            if res.returncode == 0:
                print("  [OK] dsh-grill-me installed successfully!")
                return
    print("  >>> Install in Harness Web UI: Settings -> Plugins -> Add Plugin -> enter `dsh-grill-me`.")


def main() -> int:
    parser = argparse.ArgumentParser(description="sciplot-flow-skill v1.0.0 Cross-Platform Installer & Environment Configurator")
    parser.add_argument("--target", choices=["dsh", "agents", "claude", "both"], default="dsh", help="Skill target directory (default: dsh -> ~/.dsh/skills)")
    parser.add_argument("--custom-dir", default=None, help="Custom root directory for skill installation")
    parser.add_argument("--gallery-dir", default=None, help="Path to AgentFigureGallery (new install or existing/offline directory)")
    parser.add_argument("--skip-gallery", action="store_true", help="Skip AgentFigureGallery setup")
    parser.add_argument("--skip-full-pack", action="store_true", help="Install lite gallery only; skip 16,341-figure pack download")
    parser.add_argument("--hf-mirror", action="store_true", help="Prefer hf-mirror.com when syncing the full figure pack")
    parser.add_argument("--skip-plot-env", action="store_true", help="Skip Python/R plotting environment setup")
    parser.add_argument("--use-venv", action="store_true", help="Force native Python venv (~/.sciplot-flow-skill/.venv) instead of Conda")
    parser.add_argument("--install-r-pkgs", action="store_true", help="Automatically install R plotting packages (scripts/install_r_packages.R)")
    parser.add_argument("--skip-r-pkgs", action="store_true", help="Explicitly skip R plotting package installation (effective in -y mode)")
    parser.add_argument("--r-bioc", action="store_true", help="Also install Bioconductor ComplexHeatmap when installing R packages")
    parser.add_argument("--r-mirror", default=None, help="Custom CRAN mirror URL")
    parser.add_argument("--no-shortcut", action="store_true", help="Do not create a desktop shortcut")
    parser.add_argument("--no-mirror", action="store_true", help="Force official PyPI for pip")
    parser.add_argument("--mirror", action="store_true", help="Force Tsinghua mirror for pip (temporarily clears proxy env vars)")
    parser.add_argument("-y", "--yes", action="store_true", help="Non-interactive mode (required for AI Agent-assisted setup)")
    args = parser.parse_args()

    print("=" * 64)
    print("  sciplot-flow-skill v1.0.0 Installer & Environment Configurator")
    print("=" * 64)

    if sys.version_info < (3, 9):
        print(f"[ERROR] Python {sys.version.split()[0]} detected; Python >= 3.9 is required.", file=sys.stderr)
        return 1

    proxy_info = probe_proxy_health()
    for w in proxy_info.get("warnings", []):
        print(f"[Proxy Notice] {w}")

    use_mirror = decide_use_mirror(args, proxy_info)

    print("\n" + "=" * 64)
    print("  [Step 1/5] Install sciplot-flow-skill Skill Files")
    print("=" * 64)
    targets = resolve_skill_targets(args.target, args.custom_dir)
    for t_root in targets:
        dst = t_root / "sciplot-flow-skill"
        _copy_skill_files(dst)
        print(f"  [OK] Skill installed to: {dst}")

    if not args.skip_gallery:
        try:
            setup_agent_figure_gallery(args, targets, use_mirror)
        except Exception as exc:
            print(f"\n  [Skipped] AgentFigureGallery setup encountered an error ({exc}); skipped gallery and shortcut, continuing.")
    else:
        print("\n  [Steps 2-3/5] Skipped AgentFigureGallery and desktop shortcut via --skip-gallery.")

    if not args.skip_plot_env:
        setup_python_and_r_packages(args, use_mirror)

    setup_grill_me(args)

    print("\n>>> Running final full-stack diagnostics (sciplot_cli.py doctor) ...")
    cli_path = targets[0] / "sciplot-flow-skill" / "scripts" / "sciplot_cli.py"
    subprocess.run([sys.executable, str(cli_path), "doctor"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())