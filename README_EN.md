# sciplot-flow-skill

<p align="center">
  <a href="README.md">简体中文</a> | <b>English</b>
</p>

> A **publication-grade scientific plotting Agent workflow** for researchers: positioned as an **"all-in-one pipeline for routine experimental tables + downstream publication-grade redrawing engine for complex single-cell & multi-omics data"**. Integrates **[AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery) (16,341 open scientific reference figures)**, **`grill-me` interactive requirement alignment**, **zero-boilerplate multi-omics data inspection (Python CLI + standalone Base-R `.rds`/`.RData` inspector)**, and **audit-ready code/statistics archiving**.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen.svg)](https://github.com/Rongji-Sun/sciplot-flow-skill/releases)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](#2-prerequisites)
[![R 4.2+ Optional](https://img.shields.io/badge/R-4.2%2B%20Optional-276DC3.svg)](#22-install-r-and-rstudio-optional--only-if-you-need-ggplot2--seurat)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#3-installation--one-click-setup)

<p align="center">
  <img src="assets/showcase_scrna_atlas.jpg" width="95%" alt="sciplot-flow-skill multi-panel single-cell atlas redrawing showcase">
  <br>
  <em>Publication-grade multi-panel single-cell atlas redrawing showcase (style-transferred from top-tier journal references in AgentFigureGallery via standalone scripts)</em>
</p>

<details open>
<summary><b>View more plotting showcases & local reference gallery UI</b></summary>

| Correlation Matrix Heatmap (Auto-Stats & Palette) | Grouped Scatter + Marginal Density Distribution |
| :---: | :---: |
| <img src="assets/showcase_heatmap.jpg" width="100%" alt="Spearman Correlation Heatmap"> | <img src="assets/showcase_distribution.jpg" width="100%" alt="Grouped Scatter and Marginal Density Plot"> |

<p align="center">
  <img src="assets/harness_workflow_demo.gif" width="92%" alt="sciplot-flow-skill workflow demo in DeepSeek Harness">
  <br>
  <em>End-to-end workflow demo in DeepSeek Harness (zero-code data inspection → interactive alignment → standalone script plotting & audit archiving)</em>
</p>

<p align="center">
  <img src="assets/gallery_select_guide.gif" width="92%" alt="Local 16,341-figure reference gallery UI">
  <br>
  <em>Local 16,341-figure reference gallery UI (click <b>Select</b> on your preferred style for automatic agent bundling and provenance tracking)</em>
</p>

</details>

---

## 1. Core Positioning, Prerequisites & Scope Boundaries

### 1.1 Clear Division of Labor for Two Types of Research Data
- **Routine Wet-Lab / Clinical / Toxicology / Epidemiology Tables (End-to-End Pipeline)**: Pass raw `.xlsx` / `.csv` files directly. `sciplot-flow-skill` handles the entire workflow: *zero-code inspection → dirty-data cleaning → statistical testing → gallery style selection → independent per-figure script generation → audit archiving*.
- **Complex Single-Cell & Multi-Omics Datasets (Downstream Redrawing & Multi-Panel Layout Engine)**: Upstream tasks such as QC, doublet removal, batch integration, and biological annotation for scRNA-seq (Seurat v5 / Scanpy), Bulk RNA-seq, or untargeted metabolomics **should be completed in dedicated bioinformatics pipelines first**. Then hand the processed `.rds` / `.RData` / `.h5ad` objects or lightweight exported tables to `sciplot-flow-skill` to reproduce publication-grade single or multi-panel figures.

### 1.2 Intended Audience & Prerequisites
This tool is **not a zero-code "click-and-pray" black box**; it is a **reproducible, code-level plotting workflow** built for researchers. When submitting to journals or responding to reviewers, you should be able to read and independently re-run the generated Python / R scripts. Before starting, you should:
- Be comfortable with basic terminal commands and able to install **Miniconda (Python)** (and optionally **R / RStudio**);
- Have **Git** and a Skills-compatible AI Agent client installed (**DeepSeek Harness (`dsh`)** recommended; also compatible with Claude Code / Codex).

> **Hassle-Free Setup**: Once base **Miniconda** (and optional **R**) is installed, all **Python plotting packages**, **R plotting packages**, **`AgentFigureGallery` integration**, and **desktop shortcuts** can be configured in one click via the installer script or delegated directly to **DeepSeek Harness**.

### 1.3 Supported Data Types & Boundaries

| Tier | Data / Omics Type | Automated Inspection & Specialized Support | Typical Output Figures |
| :--- | :--- | :--- | :--- |
| **First-Class Native Support** | **Wet-Lab / Clinical Baseline / Toxicology / Epidemiology Tables** | `.xlsx/.csv/.tsv`: encoding compatibility, SHA-256 checksum, all-zero columns & dirty strings (`<0.01`/ND), Shapiro-Wilk normality, outlier & high-collinearity warnings | Box/violin + jitter plots, trend lines, clustered correlation heatmaps, partial correlation scatter plots |
| | **Bulk RNA-seq & Single-Cell Transcriptomics** | DEG tables, GO/KEGG/GSEA tables, expression matrices, zero-memory `.h5ad` reading, **Seurat v5/v4 `.rds`/`.RData`/`.rda`** (detects unmerged `Assay5` `Layers` and prompts `JoinLayers()`), **lightweight handoff bundle (`exported_scrna_bundle`)** | Hybrid-rasterized volcano plots & multi-panel UMAPs, Top-N expression heatmaps, pathway bubble plots, cell proportion bars, marker dot plots |
| | **Metabolomics / Lipidomics** | Auto-detects `VIP` / `FC` / `log2FC` / `m/z` / `RT`, pooled `QC` columns, and zero/missing rates (80% rule alert) | PCA/OPLS-DA score plots (with QC), VIP lollipop plots, volcano plots, heatmaps, pathway impact bubble plots |
| | **Proteomics / PTMs** | Auto-screens and flags `REV__` / `CON__` decoy/contaminant entries and missingness | Volcano plots, clustered heatmaps, PCA, key protein boxplots |
| | **Microbiome / Metagenomics** | OTU/ASV/taxonomy tables, `phyloseq` `.rds`/`.RData`: sparsity & relative abundance vs. count scale detection | Top-10 genus stacked bar plots, Alpha diversity boxplots, PCoA/NMDS |
| | **Clinical Survival / Regression / ML Evaluation** | Survival tables (Time + Event), Cox/Logistic summaries (HR/OR + 95% CI), AUROC/F1/SHAP tables | Kaplan-Meier curves (with Risk Table), log-scale forest plots, ROC/PR curves, confusion matrices |
| **Downstream Summary Tables** | **Epigenomics / Spatial Transcriptomics / Networks / MD Trajectories** | Differential peak/DMP tables, CellChat/WGCNA matrices, MD RMSD/RMSF/Rg trajectory tables | Downstream stats/heatmaps/line plots (use IGV for genome tracks, Cytoscape for large networks) |
| **Explicitly Out of Scope** | **Raw Sequencing/MS Binaries, 3D Structures, Raw Microscopy** | `.fastq`, `.bam`, `.vcf`, `.raw`, `.mzML`, `.pdb`, `.xtc`, `.czi`/`.nd2` | Use dedicated upstream/rendering tools (PyMOL, VMD, Fiji, MS-DIAL, etc.) |

---

## 2. Prerequisites

Skip to [Section 3](#3-installation--one-click-setup) if your environment is already set up.

### 2.1 Install Miniconda (Required)

- **Windows**: Download the 64-bit installer from the [official Miniconda page](https://docs.conda.io/en/latest/miniconda.html) (avoid non-ASCII characters or spaces in the install path), then run in **Anaconda Powershell Prompt**:
  ```powershell
  conda init powershell
  conda config --set auto_activate_base false
  ```
- **Linux / macOS**:
  ```bash
  # Linux x86_64 (for macOS Apple Silicon, download MacOSX-arm64.sh from the official site)
  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O miniconda.sh
  bash miniconda.sh -b -p "$HOME/miniconda3"
  "$HOME/miniconda3/bin/conda" init bash
  "$HOME/miniconda3/bin/conda" config --set auto_activate_base false
  source ~/.bashrc
  ```

### 2.2 Install R and RStudio (Optional — only if you need `ggplot2` / Seurat)

> R is completely optional: if R is not installed, `sciplot-flow-skill` automatically hides R options and runs purely in Python. If you need R, **install system-level R rather than installing RStudio via Conda**.

- **Windows**: Install **R** and **Rtools** from [CRAN Windows](https://cran.r-project.org/bin/windows/base/), and optionally [RStudio Desktop](https://posit.co/downloads). The installer auto-discovers R via `PATH`, `R_HOME`, and the Windows Registry (even on custom drives).
- **Linux (Ubuntu / Debian)**: Install `r-base` and `r-base-dev` following the [CRAN Ubuntu Guide](https://cran.r-project.org/bin/linux/ubuntu/), and pre-install common system build libraries:
  ```bash
  sudo apt update && sudo apt install -y \
    build-essential gfortran cmake pkg-config \
    libuv1-dev libcurl4-openssl-dev libssl-dev libxml2-dev libgit2-dev \
    libfontconfig1-dev libharfbuzz-dev libfribidi-dev \
    libfreetype6-dev libpng-dev libtiff-dev libjpeg-dev libcairo2-dev
  ```
- **macOS**: Install the appropriate `.pkg` from [CRAN macOS](https://cran.r-project.org/bin/macosx/).

### 2.3 Install an AI Agent Client (DeepSeek Harness Recommended)
Ensure **Git** and **Node.js 24.x** are installed, then install DeepSeek Harness globally:
```bash
npm install -g @deepseek-ai/dsh pnpm
dsh --version
```

### 2.4 About `AgentFigureGallery` (Upstream Visual Reference Dependency)
The visual reference gallery, bundle export, and personal style memory (`LIVING_STYLE_GUIDE.md`) are powered by **[Dsadd4/AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery)** (MIT License).
- **Manual setup & full docs**: See 👉 **[Dsadd4/AgentFigureGallery README](https://github.com/Dsadd4/AgentFigureGallery#readme)**;
- **Zero-hardcoding auto-discovery**: Regardless of where `AgentFigureGallery` is installed, running `install.py` (or setting `AGENT_FIGURE_GALLERY_ROOT`) automatically links it, and supports dragging in an existing/offline directory with automatic `.venv` repair;
- **Optional module**: You can try `sciplot-flow-skill` without installing the gallery (or in offline environments) by uploading 1–2 target journal screenshots directly in chat or using built-in journal palettes (NPG / Science / Lancet / Okabe-Ito).

---

## 3. Installation & One-Click Setup

Clone this repository (or download and extract `.zip` from [Releases](https://github.com/Rongji-Sun/sciplot-flow-skill/releases)):
```bash
git clone https://github.com/Rongji-Sun/sciplot-flow-skill.git
cd sciplot-flow-skill
```

> **Note**: On Linux / macOS, replace `python` with `python3` if `python: command not found` occurs.

#### Gallery Setup Modes (4-Way Choice in Step 2/5)

| Mode | Interactive Option / CLI Flag | Disk & Network Requirements | Desktop Shortcut |
| :--- | :--- | :--- | :---: |
| **Full Gallery (Recommended)** | Option `[1]` / default | Requires GitHub & Hugging Face access (or mirror); reserve 4–5 GB disk space for 16,341 figures | Yes |
| **Lite Gallery (Quick Trial)** | Option `[2]` / `--skip-full-pack` | Clones framework & built-in demos only; skips the 1.87 GB full figure pack | Yes |
| **Link Local / Offline Dir** | Option `[3]` / `--gallery-dir "<path>"` | Reuses an existing or offline-copied gallery directory; auto-validates & rebuilds `.venv` | Yes |
| **Skip Gallery (Workflow Only)** | Option `[4]` / `--skip-gallery` | No GitHub access required; fastest setup; upload journal screenshots directly during plotting | No |

Choose either **Method A (AI-Assisted via Harness)** or **Method B (One-Click Script)**.

### Method A: AI-Assisted Setup via DeepSeek Harness (Recommended)

Launch `dsh web` inside the repository folder and paste the following prompt. Harness will confirm your gallery mode and paths via interactive cards and run the installer non-interactively:

```text
Please read README_EN.md in this repository and follow the "Agent-Assisted Installation Protocol" to install sciplot-flow-skill, configure AgentFigureGallery, install Python/R plotting packages, and run the final doctor check. First confirm with me via interactive prompt: (1) gallery setup mode (full / lite / existing local directory / skip), (2) whether to install R plotting packages, and (3) whether to create a desktop shortcut. Never run interactive commands that block waiting for stdin.
```

<details>
<summary><b>Agent-Assisted Installation Protocol (for DeepSeek Harness / Claude Code — human users do not need to type this)</b></summary>

1. **No blocking calls**: Never run `python install.py` without `-y` (it blocks on `input()`). Always pass `-y` along with explicit CLI flags reflecting user choices.
2. **Probe first, then ask**: Run `python scripts/sciplot_cli.py probe` to detect existing Python/Conda, R, proxy settings, and `AgentFigureGallery` paths, then use `ask_user_question` to confirm in one step:
   - **`AgentFigureGallery` mode** (4 choices):
     - Full gallery (16,341 figures, ~1.87 GB): pass `--gallery-dir "<path>"` and optionally `--hf-mirror`;
     - Lite gallery (framework + built-in demos, keeps desktop shortcut): pass `--skip-full-pack`;
     - Existing/offline local directory: pass `--gallery-dir "<existing_path>"`;
     - Skip gallery (recommended for offline environments): pass `--skip-gallery` (no desktop shortcut; core plotting workflow works normally).
   - **Python & R plotting environment**: Confirm Conda `sciplot` vs. native venv (`--use-venv`); if R is detected, confirm `--install-r-pkgs` (optionally `--r-bioc` for omics heatmaps) vs. `--skip-r-pkgs`.
   - **Network & mirrors**: The installer auto-probes proxies/VPNs and selects between official PyPI/CRAN and Tsinghua mirrors with automatic fallback; manual `--mirror` / `--no-mirror` is usually unnecessary.
   - **Desktop shortcut**: Only applies when gallery is installed/linked; pass `--no-shortcut` to disable.
3. **Execute & verify**: Run the assembled non-interactive command (e.g., `python install.py -y --gallery-dir "<path>" --install-r-pkgs`, add `--skip-full-pack` for lite, or `python install.py -y --skip-gallery --skip-r-pkgs`), then run `python scripts/sciplot_cli.py doctor` and remind the user to install `dsh-grill-me` and restart `dsh web`.

</details>

### Method B: Manual One-Click Script

- **Windows**: Double-click **`setup.bat`** (or run `python install.py` in PowerShell)
- **Linux / macOS**: Run **`bash setup.sh`** (or `python3 install.py`)

The installer automatically: ① copies the skill to `~/.dsh/skills/sciplot-flow-skill`; ② offers the 4-way `AgentFigureGallery` setup and optional desktop shortcut; ③ creates an isolated Python plotting environment (Conda `sciplot` or `~/.sciplot-flow-skill/.venv`, with automatic venv fallback on Conda timeout) and installs `requirements-plot.txt`; ④ detects local R and installs 14 core R plotting packages via `scripts/install_r_packages.R` (`ggplot2`, `ggpubr`, `patchwork`, `pheatmap`, `ggrepel`, `ggrastr`, etc.); ⑤ runs `doctor` full-stack diagnostics.

### Network, Proxy & Offline Resilience

- **VPN / Proxy Conflict Auto-Healing**: Automatically detects env proxies, OS system proxies, and global TUN VPNs via live latency probing; routes to official PyPI/CRAN when VPN is active and falls back automatically if either source fails.
- **Graceful Offline Degradation**: If GitHub is unreachable when installing the gallery, the installer cleanly skips the gallery and shortcut and finishes installing the skill and Python/R environments without aborting.
- **Upgrade Anytime**: To upgrade from "No Gallery" or "Lite Gallery" to the full 16,341-figure pack, simply re-run `python install.py` and select the desired mode.

<details>
<summary><b>Common CLI Flags & Standalone Install Commands</b></summary>

```bash
# 1-second skill-only update (leaves gallery and environments untouched)
python install.py --skip-gallery --skip-plot-env -y

# Non-interactive lite gallery setup (keeps desktop shortcut, skips 1.87 GB pack)
python install.py -y --skip-full-pack

# Update skill and install Python + R plotting packages (skipping gallery)
python install.py --skip-gallery --install-r-pkgs

# Non-interactive full setup without R packages
python install.py -y --skip-r-pkgs

# Force lightweight venv and install to both dsh & agents skill directories
python install.py --use-venv --target both

# Standalone R plotting packages install (add --bioc for ComplexHeatmap)
Rscript scripts/install_r_packages.R --bioc
```

</details>

### Optional Enhancement: Install `grill-me` Interactive Plugin
Pairing with `dsh-grill-me` displays interactive selection cards at each decision point (without it, or in Claude Code / Codex, the workflow degrades gracefully to standard multi-turn text confirmation):
- **Harness Web UI**: `Settings → Plugins → Add Plugin` → enter `dsh-grill-me`;
- **CLI**: `dsh plugin install dsh-grill-me`.

---

## 4. From Zero to Your First Publication-Grade Figure: 5-Step Workflow

> **Important**: After initial installation or updates, **restart `dsh web` once** so Harness re-indexes `/sciplot-flow-skill`.

### Step 1: Launch Harness in Your Project Directory & Initialize Workspace
`cd` into your target project directory, run `dsh web`, start a new chat, and send:
```text
/sciplot-flow-skill Please initialize the standardized scientific plotting workspace in the current directory.
```
- Want a quick test drive with no data prepared? Send:
  ```text
  /sciplot-flow-skill Run the built-in demo end-to-end in the current directory to walk me through zero-code inspection, gallery selection, and standalone script plotting.
  ```

### Step 2: Place or Reference Your Data
The agent runs `sciplot_cli.py init` to create `01_raw_data/`, `02_plot_data/`, and `03_figures_work/` and pauses on a non-timeout card:
- **Routine tables (`< 50 MB`)**: Drop raw files into `01_raw_data/` (read-only protected), or pre-cleaned tables into `02_plot_data/`;
- **Large single-cell / multi-omics objects (`.rds` / `.RData` / `.h5ad` / export dirs)**: **Do not copy large files**—just paste their original read-only path in chat.

### Step 3: Zero-Code Inspection & Statistical Alignment
Click "Data Ready" in the card. The agent runs `sciplot_cli.py probe` and `sciplot_cli.py inspect` (or zero-memory `scan-dir` for directories) and summarizes findings:
- Routine tables: group sample sizes `n`, all-zero columns, dirty strings (`<0.01`/ND), normality tests, high-collinearity alerts, and recommended statistical tests;
- Omics/single-cell: dimensions, Seurat v5 `Assay5/Layers` status, DEG/metabolite counts, or contaminant warnings.
Confirm cleaning rules, group order, statistical tests, and plotting language (Python / R) in the prompt card.

### Step 4: Pick a Reference Style (AI-Launched, Pre-Selected, or Screenshot)
- **Option 1 (AI-Launched)**: The agent recommends 2–4 plot types, launches `http://127.0.0.1:8765/`, and waits (auto-prints SSH port-forwarding instructions on remote Linux servers);
- **Option 2 (Desktop Shortcut Pre-Selection)**: Double-click **`Open SciPlot Gallery`** on your desktop anytime to browse and pick styles in advance, then let Harness scan today's selected sessions (see [Scenario 3](#scenario-3-daily-workflow--browse-via-desktop-shortcut-then-run-in-harness)).

> **⚠️ Critical Tip**: In the browser gallery, **always click the `Select` button (purple active state)** on target cards—do not only click `Like`! Only `Select`ed figures are exported to `reference_bundle.json`. If you switched plot types and forgot the Session ID, simply click "Done Selecting" in Harness—it automatically runs `gallery sessions --today` to recover all sessions selected today.

- **Option 3 (No Gallery / Offline Mode)**: Drag 1–2 screenshots from target journal papers directly into chat as layout/palette references, or instruct the agent to use built-in journal palettes (Nature/NPG, Science, Lancet, Okabe-Ito colorblind-safe).

### Step 5: Standalone Script Generation, Refinement & Style Memory
1. Outputs are archived under `03_figures_work/fig_work_<timestamp>_<task>/`: if cleaning or extraction is needed, `scripts/00_extract_plot_data.*` writes lightweight CSVs to `02_plot_data/`; each plot type gets its own independent `01_*.py/.R`, `02_*.py/.R`, outputting **300 DPI PNG + editable vector/hybrid-rasterized PDF + live-computed `audit/stats_*.csv` + environment snapshot**.
2. Automatic print-grade visual self-check (minimum font size, UMAP whitespace & deduplicated legends, highlight density, marker row scaling).
3. Request iterative tweaks directly on the PNG (because scripts read lightweight CSVs, re-rendering takes seconds). When satisfied, choose **`approve`** in the wrap-up card to save your preferences to `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`.

---

## 5. Prompt Templates for Common Research Scenarios

> **Tip**: All prompts assume `dsh web` was launched in your target project directory. Replace `<...>` placeholders with your actual filenames or paths.

### Scenario 0: Initialize a New Project Workspace
```text
/sciplot-flow-skill Using the current directory as the project root, initialize the standardized plotting folders (01_raw_data / 02_plot_data / 03_figures_work) and wait for me to place my data.
```

### Scenario 1: Routine Wet-Lab / Clinical / Metabolomics Table
```text
/sciplot-flow-skill Using the current directory as the project root, my raw table is in 01_raw_data/<your_data.xlsx>. Run zero-code data inspection (missingness, all-zero columns, outliers, normality), then let me pick reference styles in the gallery, generate independent scripts for each plot type, and archive audit tables.
```

### Scenario 2: Single-Cell Seurat v5 Downstream Multi-Panel Redrawing (Recommended)

After completing upstream scRNA-seq analysis (QC, SCTransform/Harmony, clustering, annotation), **append this 10-line handoff snippet** to export a lightweight bundle (`scan-dir` auto-detects it as `exported_scrna_bundle`, enabling second-level iterative redrawing without reloading multi-GB `.rds`/`.RData` files):

```r
# ---- Seurat v5 Upstream Handoff Snippet ----
export_dir <- "<your_export_dir, e.g., results/annotated_export_for_plot>"
dir.create(export_dir, recursive = TRUE, showWarnings = FALSE)

DefaultAssay(seurat_obj) <- "RNA"
seurat_obj[["RNA"]] <- JoinLayers(seurat_obj[["RNA"]])  # Merge Seurat v5 layers

counts <- LayerData(seurat_obj, assay = "RNA", layer = "counts")
Matrix::writeMM(counts, file.path(export_dir, "counts.mtx"))
write.csv(rownames(counts), file.path(export_dir, "genes.csv"), row.names = FALSE)
write.csv(colnames(counts), file.path(export_dir, "barcodes.csv"), row.names = FALSE)
write.csv(seurat_obj@meta.data, file.path(export_dir, "metadata.csv"), row.names = TRUE)
write.csv(as.data.frame(Embeddings(seurat_obj, "umap")), file.path(export_dir, "umap_embeddings.csv"), row.names = TRUE)
```

Then launch Harness in your plotting project directory:
```text
/sciplot-flow-skill Using the current directory as the project root, initialize the workspace first. My upstream scRNA-seq results directory (read-only reference, do NOT copy large files) is at <absolute_path_to_upstream_dir>. Run scan-dir to inspect the lightweight bundle or .rds/.RData files, then extract target markers and plot a multi-panel single-cell atlas (with hybrid-rasterized PDF) based on my selected gallery reference.
```

### Scenario 3: Daily Workflow — Browse via Desktop Shortcut, Then Run in Harness
1. Double-click **`Open SciPlot Gallery`** on your desktop, browse the 16,341 figures, and click **`Select`** on your favorite styles (cross-plot-type selection supported, no need to remember Session IDs);
2. Launch `dsh web` in your project directory and send:
```text
/sciplot-flow-skill Using the current directory as the project root, I already selected reference figures in the local gallery via the desktop shortcut (clicked Select). Run gallery sessions --today to fetch today's selected sessions, and plot my data in 01_raw_data/<your_data.xlsx> (or read-only external path <external_path>) using independent scripts matching the selected styles.
```

### Scenario 4: Without `AgentFigureGallery` — Reference Screenshots or Built-In Palettes
*(Ideal for offline environments: drag 1–2 journal figure screenshots into chat alongside this prompt)*
```text
/sciplot-flow-skill Using the current directory as the project root, my raw table is in 01_raw_data/<your_data.xlsx>. AgentFigureGallery is not installed locally—skip the gallery step, complete zero-code inspection and alignment, and generate independent scripts + audit tables following my uploaded reference screenshots (or Nature/NPG palette and layout standards).
```

---

## 6. Built-In CLI Reference & Audit Directory Structure

> **Path note**: Commands below assume you are in the `sciplot-flow-skill` repo root. From a project directory, replace `scripts/sciplot_cli.py` with `~/.dsh/skills/sciplot-flow-skill/scripts/sciplot_cli.py` (Windows PowerShell: `"$env:USERPROFILE\.dsh\skills\sciplot-flow-skill\scripts\sciplot_cli.py"`).

```bash
python scripts/sciplot_cli.py init --root .                                  # Initialize workspace in current directory
python scripts/sciplot_cli.py doctor                                         # Full-stack environment diagnostics
python scripts/sciplot_cli.py scan-dir "<path_to_omics_results_dir>"         # Zero-memory scan of .rds/.RData/.h5ad & bundles
python scripts/sciplot_cli.py inspect examples/demo_dirty_data.xlsx          # Zero-code data inspection
Rscript scripts/inspect_rds.R "<path_to_file.rds_or_.RData>"              # Standalone zero-dependency Base-R inspector
python scripts/sciplot_cli.py gallery sessions --today                       # Recover all gallery sessions selected today
python scripts/sciplot_cli.py shortcut                                       # Create/refresh desktop shortcut for local gallery
```

Auto-generated audit-ready directory tree:
```text
./ (Current project root)
├── 01_raw_data/                          # Raw tables (read-only, never overwritten; >50MB omics referenced in-place)
├── 02_plot_data/                         # Cleaned or extracted lightweight plotting CSVs
└── 03_figures_work/
    └── fig_work_<YYYYMMDD_HHMM>_<task>/
        ├── data_snapshot_info.md         # Read-only data path, SHA-256 (or fast fingerprint), sample/cell counts
        ├── references/                   # Provenance copy of selected AgentFigureGallery reference_bundle_*.json
        ├── scripts/                      # 00_extract_plot_data.* and strictly independent 01_*.py/.R, 02_*.py/.R
        ├── figures/                      # 300 DPI PNG + editable vector / hybrid-rasterized PDF
        └── audit/                        # Live-computed stats_*.csv, package version snapshot & RUN_LOG.md
```

---

## 7. Troubleshooting FAQ

| Issue | Cause & One-Line Fix |
| :--- | :--- |
| **Can I use this skill without `AgentFigureGallery` (or offline)?** | Yes. `AgentFigureGallery` is an optional visual reference module. Without it, drag 1–2 journal screenshots into chat or specify built-in palettes (NPG / Science / Lancet / Okabe-Ito) to run the full stats & plotting pipeline. |
| **No `Open SciPlot Gallery` desktop shortcut after install?** | Shortcuts are only created when a full, lite, or local gallery is configured (and `--no-shortcut` is not passed). If skipped or offline during setup, re-run `python install.py` once online. |
| **`conda create -n sciplot` fails with `ReadTimeoutError`** | Proxy/VPN conflicting with domestic mirror entries in `.condarc`. Run `conda create -n sciplot python=3.11 -c conda-forge --override-channels -y`, or pass `--use-venv` to use native Python venv. |
| **Want to reuse an existing Conda environment instead of `sciplot`** | Run `python install.py --skip-gallery --skip-plot-env -y`, then set `{"conda_env": "<your_env_name>"}` in `~/.sciplot-flow-skill/config.json` and verify with `sciplot_cli.py doctor`. |
| **`/sciplot-flow-skill` not showing up in Harness after install** | Newly installed skills require a client restart to refresh the slash-command index. Fully close and relaunch `dsh web`. |
| **Gallery export bundle is empty after browsing** | You clicked `Like` instead of **`Select`**. Return to the browser, activate `Select` on the target cards, and continue. |
| **Cannot open `http://127.0.0.1:8765/` on a remote Linux server** | Set up SSH port forwarding from your local machine: `ssh -L 8765:127.0.0.1:8765 <user>@<server_ip>`, then open the URL in your local browser. |
| **Missing CJK glyphs (tofu boxes) on Linux plots** | Install CJK fonts on Ubuntu/Debian (`sudo apt install -y fonts-noto-cjk`) and clear `~/.cache/matplotlib`, or map headers to English publication labels. |

---

## Acknowledgements & License

- Visual reference retrieval, gallery UI, and style memory are built on **[Dsadd4/AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery)** (MIT License).
- Released under the [MIT License](LICENSE). Issues and PRs are welcome.