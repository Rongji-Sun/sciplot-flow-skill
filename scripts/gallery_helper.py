#!/usr/bin/env python3
"""
AgentFigureGallery helper for sciplot-flow-skill v1.0.0.
  - Zero hardcoded paths (uses env_probe.probe_gallery).
  - Supports BOTH v0.2+ `export_bundle/reference_bundle.json` and legacy `reference_bundle.json`.
  - Tracks multiple plot-type sessions & detects port 8765 collisions / SSH forwarding.
  - Supports `feedback` to update LIVING_STYLE_GUIDE.md aesthetic memory.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

from env_probe import probe_gallery

SESSION_ID_RE = re.compile(r"(gallery_[A-Za-z0-9_\-]+)")


def is_port_open(host: str = "127.0.0.1", port: int = 8765) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def is_ssh_session() -> bool:
    return bool(os.environ.get("SSH_CLIENT") or os.environ.get("SSH_TTY") or os.environ.get("SSH_CONNECTION"))


def _find_bundle_json(session_dir: Path) -> Path | None:
    for cand in (session_dir / "export_bundle" / "reference_bundle.json", session_dir / "reference_bundle.json"):
        if cand.is_file():
            return cand
    return None


def _extract_selected_count(session_dir: Path) -> tuple[int, list[str], str | None]:
    selected_ids: list[str] = []
    plot_type: str | None = None
    for fpath in [
        session_dir / "selection.json", session_dir / "selections.json", session_dir / "session.json",
        session_dir / "state.json", session_dir / "export_bundle" / "reference_bundle.json",
        session_dir / "reference_bundle.json", session_dir / "manifest.json",
    ]:
        if not fpath.is_file():
            continue
        try:
            data = json.loads(fpath.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            if not plot_type:
                plot_type = data.get("plot_type") or data.get("query_plot_type")
            for key in ("selected_ids", "selected_figure_ids", "selected", "selections", "selected_references"):
                val = data.get(key)
                if isinstance(val, list) and val:
                    for item in val:
                        if isinstance(item, str):
                            selected_ids.append(item)
                        elif isinstance(item, dict):
                            fid = item.get("id") or item.get("figure_id") or item.get("candidate_id")
                            if fid:
                                selected_ids.append(str(fid))
            if not selected_ids and isinstance(data.get("candidates"), list):
                for item in data["candidates"]:
                    if isinstance(item, dict) and item.get("selected"):
                        fid = item.get("id") or item.get("figure_id")
                        if fid:
                            selected_ids.append(str(fid))
    if not plot_type:
        m = re.match(r"gallery_([a-z_]+?)_(?:random_)?\d+$", session_dir.name)
        if m:
            plot_type = m.group(1)
    dedup = list(dict.fromkeys(selected_ids))
    return len(dedup), dedup, plot_type


def list_sessions(today_only: bool = False, limit: int = 20) -> dict[str, Any]:
    g = probe_gallery()
    if not g.get("gallery_root"):
        return {"ok": False, "error": "AgentFigureGallery not found", "sessions": []}
    sessions_root = Path(g["gallery_root"]) / "outputs" / "reference_sessions"
    if not sessions_root.is_dir():
        return {"ok": True, "gallery_root": g["gallery_root"], "sessions": []}
    today_str = date.today().isoformat()
    entries = []
    for d in sessions_root.iterdir():
        if not d.is_dir():
            continue
        mtime = d.stat().st_mtime
        dt = datetime.fromtimestamp(mtime)
        if today_only and dt.date().isoformat() != today_str:
            continue
        sel_cnt, sel_ids, ptype = _extract_selected_count(d)
        entries.append({
            "session_id": d.name, "plot_type": ptype, "selected_count": sel_cnt,
            "selected_ids": sel_ids[:10], "has_bundle": _find_bundle_json(d) is not None,
            "modified_time": dt.isoformat(timespec="seconds"), "mtime_ts": mtime,
        })
    entries.sort(key=lambda x: x["mtime_ts"], reverse=True)
    for e in entries:
        e.pop("mtime_ts", None)
    return {
        "ok": True, "gallery_root": g["gallery_root"],
        "server_running_8765": is_port_open("127.0.0.1", 8765),
        "is_ssh_remote": is_ssh_session(), "sessions": entries[:limit],
    }


def open_gallery_sessions(plot_types: list[str], limit: int = 50, port: int = 8765) -> dict[str, Any]:
    g = probe_gallery()
    if not g.get("installed"):
        return {"ok": False, "error": "AgentFigureGallery is not installed or CLI missing.", "gallery": g}
    cli_bin, gallery_root = g["cli_bin"], g["gallery_root"]
    created_sessions = []
    for ptype in plot_types:
        res = subprocess.run([cli_bin, "gallery", "--plot-type", ptype, "--limit", str(limit)], cwd=gallery_root, capture_output=True, text=True, timeout=60)
        out = (res.stdout or "") + "\n" + (res.stderr or "")
        match = SESSION_ID_RE.search(out)
        created_sessions.append({"plot_type": ptype, "session_id": match.group(1) if match else None, "returncode": res.returncode, "output_tail": "\n".join(out.strip().splitlines()[-4:])})
    already_running = is_port_open("127.0.0.1", port)
    server_started = False
    if not already_running:
        kwargs: dict[str, Any] = {}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([cli_bin, "serve", "--host", "127.0.0.1", "--port", str(port)], cwd=gallery_root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
        for _ in range(15):
            if is_port_open("127.0.0.1", port):
                server_started = True
                break
            time.sleep(0.3)
    res_obj: dict[str, Any] = {
        "ok": True, "url": f"http://127.0.0.1:{port}/",
        "server_already_running": already_running, "server_started_now": server_started,
        "created_sessions": created_sessions, "is_ssh_remote": is_ssh_session(),
    }
    if is_ssh_session():
        res_obj["ssh_tunnel_hint"] = f"ssh -L {port}:127.0.0.1:{port} <user>@<server_ip>"
    return res_obj


def bundle_sessions(session_ids: list[str], out_dir: str | Path | None = None) -> dict[str, Any]:
    g = probe_gallery()
    if not g.get("installed"):
        return {"ok": False, "error": "AgentFigureGallery is not installed or CLI missing."}
    cli_bin, gallery_root = g["cli_bin"], Path(g["gallery_root"])
    target_dir = Path(out_dir).expanduser() if out_dir else None
    if target_dir:
        target_dir.mkdir(parents=True, exist_ok=True)
    bundled = []
    for sid in session_ids:
        res = subprocess.run([cli_bin, "bundle", "--session", sid], cwd=str(gallery_root), capture_output=True, text=True, timeout=60)
        src_bundle = _find_bundle_json(gallery_root / "outputs" / "reference_sessions" / sid)
        copied_to = None
        if src_bundle and target_dir:
            dst = target_dir / f"reference_bundle_{sid}.json"
            shutil.copy2(src_bundle, dst)
            copied_to = str(dst)
        bundled.append({
            "session_id": sid, "returncode": res.returncode,
            "bundle_path": str(src_bundle) if src_bundle else None,
            "copied_to": copied_to, "stderr_tail": "\n".join((res.stderr or "").strip().splitlines()[-3:]),
        })
    return {"ok": all(b["returncode"] == 0 and b["bundle_path"] is not None for b in bundled), "bundled": bundled}


def submit_feedback(figure_path: str | Path, verdict: str = "approve", notes: str | None = None) -> dict[str, Any]:
    g = probe_gallery()
    if not g.get("installed"):
        return {"ok": False, "error": "AgentFigureGallery is not installed."}
    fig = Path(os.path.abspath(os.path.expanduser(str(figure_path))))
    if not fig.is_file():
        return {"ok": False, "error": f"Figure not found: {fig}"}
    cmd = [g["cli_bin"], "feedback", "--figure", str(fig), "--verdict", verdict]
    if notes:
        cmd.extend(["--notes", notes])
    res = subprocess.run(cmd, cwd=g["gallery_root"], capture_output=True, text=True, timeout=60)
    return {"ok": res.returncode == 0, "returncode": res.returncode, "stdout": res.stdout.strip(), "stderr": res.stderr.strip()}
