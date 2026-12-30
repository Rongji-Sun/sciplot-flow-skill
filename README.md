# sciplot-flow-skill

<p align="center">
  <b>简体中文</b> | <a href="README_EN.md">English</a>
</p>

> 面向科研工作者的**发表级科研作图 Agent 工作流**：定位为**「常规实验小表一站式出图 + 复杂单细胞/多组学下游发表级重绘引擎」**。整合 **[AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery)（16,341 张公开科研参考图库）**、**`grill-me` 弹窗需求对齐**、**零样板代码多组学数据体检（Python CLI + 独立 Base-R `.rds`/`.RData` 体检脚本）** 与 **科研核查级代码/统计归档**。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen.svg)](https://github.com/Rongji-Sun/sciplot-flow-skill/releases)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](#二前置环境准备)
[![R 4.2+ Optional](https://img.shields.io/badge/R-4.2%2B%20Optional-276DC3.svg)](#22-安装-r-与-rstudio可选仅需要-ggplot2--seurat-绘图时安装)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#三安装-sciplot-flow-skill-与一键装包)

<p align="center">
  <img src="assets/showcase_scrna_atlas.jpg" width="95%" alt="sciplot-flow-skill 单细胞多面板科研图谱重绘示例">
  <br>
  <em>多面板单细胞图谱发表级重绘示例（基于 AgentFigureGallery 顶刊参考风格迁移与独立脚本生成）</em>
</p>

<details open>
<summary><b>查看更多出图示例与本地选图画廊界面</b></summary>

| 相关性矩阵热图（自动统计与配色）                                               | 分组散点统计 + 边际密度分布图                                                        |
|:------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------:|
| <img src="assets/showcase_heatmap.jpg" width="100%" alt="Spearman 相关性热图"> | <img src="assets/showcase_distribution.jpg" width="100%" alt="分组散点与边际密度图"> |

<p align="center">
  <img src="assets/harness_workflow_demo.gif" width="92%" alt="sciplot-flow-skill 在 DeepSeek Harness 中运行演示">
  <br>
  <em>DeepSeek Harness 中运行全流程演示（零代码数据体检 → 交互式需求对齐 → 独立脚本出图与核查归档）</em>
</p>

<p align="center">
  <img src="assets/gallery_select_guide.gif" width="92%" alt="本地 16,341 张科研图库画廊选图界面">
  <br>
  <em>本地 16,341 张参考图库画廊界面（选中心仪风格点击 <b>Select</b> 即可被智能体自动打包溯源）</em>
</p>

</details>

---

## 一、核心定位、适用门槛与边界清单

### 1.1 两类科研数据的合理分工

- **常规湿实验 / 临床 / 毒理 / 流行病学小表（一站式全流程）**：直接传入原始 `.xlsx` / `.csv`，由 `sciplot-flow-skill` 一站式完成“零代码体检 → 脏数据清洗 → 统计检验 → 逛图库挑风格 → 多图型独立出图 → 核查归档”。
- **复杂单细胞 / 多组学大数据（下游发表级重绘与多面板排版引擎）**：单细胞（Seurat v5 / Scanpy）、Bulk RNA-seq、非靶向代谢组等涉及上游质控、去双细胞、批次整合与生物学人工注释，**请先在专业生信管线中完成上游分析**，再把成品 `.rds` / `.RData` / `.h5ad` 或导出的轻量化表格交给 `sciplot-flow-skill`，复刻顶刊级单图或多面板主图。

### 1.2 适用门槛（请先看这里）

本工具**不是零基础“点击即出图”的黑盒软件**，而是面向科研人员的**可复现代码级作图工作流**——投稿或遇审稿人核查时，你需要能读懂并独立复跑最终生成的 Python / R 脚本。使用前请具备以下基础：

- 熟悉基础终端命令，能够自行安装 **Miniconda（Python）**（及按需安装 **R / RStudio**）；
- 已安装 **Git** 与支持 Skills 的 AI Agent 客户端（首选 **DeepSeek Harness (`dsh`)**，亦兼容 Claude Code / Codex）。

> **省心设计**：只要你把基础的 **Miniconda**（及可选的 **R**）装好，后续的 **Python 全部科研绘图包**、**R 全部科研绘图包**、**`AgentFigureGallery` 联动配置** 与 **桌面快捷方式**，均可通过本仓库脚本一键配置，或直接交给 **DeepSeek Harness 辅助完成**。

### 1.3 支持的数据类型与边界清单

| 适用梯队           | 数据 / 组学类型                                | 自动体检与专项支持内容                                                                                                                                                                            | 典型输出图型                                                                     |
|:------------------ |:---------------------------------------------- |:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |:-------------------------------------------------------------------------------- |
| **原生一等支持**   | **常规湿实验 / 临床基线 / 毒理 / 流病表**      | `.xlsx/.csv/.tsv`：编码兼容、SHA-256、全 0 列与脏字符（`<0.01`/未检出）、Shapiro-Wilk 正态性、离群点与高相关混杂预警                                                                              | 箱线/小提琴叠加散点、趋势折线、相关性聚类热图、偏相关散点                        |
|                    | **Bulk RNA-seq & 单细胞转录组**                | DEG 表、GO/KEGG/GSEA 表、表达矩阵、`.h5ad` 零内存读取、**Seurat v5/v4 `.rds`/`.RData`/`.rda`**（检测 `Assay5` 未合并 `Layers` 提醒 `JoinLayers()`）、**轻量化导出套装 (`exported_scrna_bundle`)** | 混合栅格化火山图与多联 UMAP、Top-N 表达热图、通路气泡图、亚群比例图、Marker 点图 |
|                    | **代谢组学 / 脂质组学**                        | 自动识别 `VIP` / `FC` / `log2FC` / `m/z` / `RT`、检测 `QC` 混样列及零值/缺失率（80% 规则提示）                                                                                                    | PCA/OPLS-DA 得分图（含 QC）、VIP 棒棒糖图、火山图、热图、通路 Impact 气泡图      |
|                    | **蛋白质组学 / 修饰组学**                      | 自动筛查并预警 `REV__` / `CON__` 反库与常见污染条目及缺失率                                                                                                                                       | 火山图、聚类热图、PCA、关键蛋白箱线图                                            |
|                    | **微生物组 / 宏基因组**                        | OTU/ASV/物种表、`phyloseq` `.rds`/`.RData`：稀疏度与相对丰度/计数尺度识别                                                                                                                         | Top 10 菌属相对丰度堆叠图、Alpha 多样性箱线图、PCoA/NMDS                         |
|                    | **临床生存 / 回归森林 / ML 评测**              | 生存表（Time+Event）、Cox/Logistic 汇总表（HR/OR+95% CI）、AUROC/F1/SHAP 表                                                                                                                       | Kaplan-Meier 生存曲线（含 Risk Table）、对数坐标森林图、ROC/PR 曲线、混淆矩阵    |
| **下游汇总表适用** | **表观组 / 空间转录组 / 网络 / MD 轨迹**       | 差异峰/DMP 汇总表、CellChat/WGCNA 矩阵、分子动力学 RMSD/RMSF/Rg 曲线表                                                                                                                            | 下游统计/热图/折线图（轨道峰图交 IGV，超大网络交 Cytoscape）                     |
| **明确不适用**     | **原始测序/质谱二进制、3D 结构、原始显微图像** | `.fastq`、`.bam`、`.vcf`、`.raw`、`.mzML`、`.pdb`、`.xtc`、`.czi`/`.nd2`                                                                                                                          | 请使用专用上游或渲染软件（PyMOL、VMD、Fiji、MS-DIAL 等）                         |

---

## 二、前置环境准备

已有环境可直接跳至 [第三节](#三安装-sciplot-flow-skill-与一键装包)。

### 2.1 安装 Miniconda（必装）

- **Windows**：前往 [Miniconda 官方下载页](https://docs.conda.io/en/latest/miniconda.html) 安装 64 位版本（安装路径请勿含中文和空格），随后在 **Anaconda Powershell Prompt** 执行：
  ```powershell
  conda init powershell
  conda config --set auto_activate_base false
  ```
- **Linux / macOS**：
  ```bash
  # Linux x86_64（macOS Apple Silicon 请从官网下载 MacOSX-arm64.sh）
  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O miniconda.sh
  bash miniconda.sh -b -p "$HOME/miniconda3"
  "$HOME/miniconda3/bin/conda" init bash
  "$HOME/miniconda3/bin/conda" config --set auto_activate_base false
  source ~/.bashrc
  ```

### 2.2 安装 R 与 RStudio（可选，仅需要 `ggplot2` / Seurat 绘图时安装）

> 未安装 R 不影响使用：`sciplot-flow-skill` 会自动隐藏 R 选项并全走 Python。如需 R，**建议安装系统级 R，不要用 Conda 安装 RStudio**。

- **Windows**：前往 [CRAN Windows](https://cran.r-project.org/bin/windows/base/) 安装 **R** 与 **Rtools**，按需安装 [RStudio Desktop](https://posit.co/downloads)。安装器会自动通过 `PATH`、`R_HOME` 与 Windows 注册表发现 R（即使装在自定义盘符目录）。
- **Linux（Ubuntu / Debian）**：按 [CRAN Ubuntu 官方指南](https://cran.r-project.org/bin/linux/ubuntu/) 安装 `r-base` 和 `r-base-dev`，并一次性预装 R 包编译常见系统依赖：
  ```bash
  sudo apt update && sudo apt install -y \
    build-essential gfortran cmake pkg-config \
    libuv1-dev libcurl4-openssl-dev libssl-dev libxml2-dev libgit2-dev \
    libfontconfig1-dev libharfbuzz-dev libfribidi-dev \
    libfreetype6-dev libpng-dev libtiff-dev libjpeg-dev libcairo2-dev
  ```
- **macOS**：前往 [CRAN macOS](https://cran.r-project.org/bin/macosx/) 安装对应芯片的 `.pkg`。

### 2.3 安装 AI Agent 客户端（首选 DeepSeek Harness）

确保已安装 **Git** 与 **Node.js 24.x**，全局安装 DeepSeek Harness：

```bash
npm install -g @deepseek-ai/dsh pnpm
dsh --version
```

### 2.4 关于视觉参考图库 `AgentFigureGallery`（上游依赖说明）

本工作流的视觉选图画廊、参考包导出与个人审美记忆（`LIVING_STYLE_GUIDE.md`）基于开源项目 **[Dsadd4/AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery)**（MIT License）。

- **手动安装与完整文档**：请直接参阅上游官方仓库 👉 **[Dsadd4/AgentFigureGallery README](https://github.com/Dsadd4/AgentFigureGallery#readme)**；
- **零硬编码自动联动**：无论你将 `AgentFigureGallery` 装在哪个盘符或目录，只要执行下方 `install.py`（或设置环境变量 `AGENT_FIGURE_GALLERY_ROOT`），`sciplot-flow-skill` 都会自动发现并对接，并支持直接拖入本地已有或离线拷贝的图库目录自动修复 `.venv`；
- **也可以不装图库先试用**：`AgentFigureGallery` 属于可选的视觉参考增强模块。若暂未安装（或无外网环境），本技能仍可直接接收用户上传的目标期刊截图，或使用内置期刊配色模板（NPG / Science / Lancet / Okabe-Ito）正常走完体检、统计与核查出图流程。

---

## 三、安装 `sciplot-flow-skill` 与一键装包

先克隆本仓库（或从 [Releases](https://github.com/Rongji-Sun/sciplot-flow-skill/releases) 下载 `.zip` 解压）：

```bash
git clone https://github.com/Rongji-Sun/sciplot-flow-skill.git
cd sciplot-flow-skill
```

> **命令提示**：下方命令中如在 Linux / macOS 提示 `python: command not found`，请将 `python` 替换为 `python3`。

#### 图库配置模式说明（安装步骤 2/5 可按需四选一）

| 模式                     | 交互选项 / CLI 参数                   | 磁盘与网络要求                                                                      | 桌面快捷方式 |
|:------------------------ |:------------------------------------- |:----------------------------------------------------------------------------------- |:------------:|
| **完整图库（推荐）**     | 选项 `[1]` / 默认                     | 需访问 GitHub 与 Hugging Face（或国内镜像），预留 4–5 GB 空间，同步 16,341 张参考图 | 有           |
| **简易图库（轻量体验）** | 选项 `[2]` / `--skip-full-pack`       | 仅克隆框架与内置示例图，不下载 1.87 GB 大图包                                       | 有           |
| **关联本地/离线目录**    | 选项 `[3]` / `--gallery-dir "<路径>"` | 复用本机已有或离线拷贝的图库目录，自动校验并重建 `.venv`                            | 有           |
| **暂不安装（纯工作流）** | 选项 `[4]` / `--skip-gallery`         | 无需访问 GitHub，安装速度最快；绘图时可直接上传目标期刊截图作为风格参考             | 无           |

提供 **方式 A（Harness 辅助安装）** 与 **方式 B（脚本一键安装）** 两种方式，任选其一即可。

### 方式 A：交给 DeepSeek Harness 辅助安装（推荐）

在仓库目录启动 `dsh web`，粘贴以下指令，Harness 会通过弹窗向你确认图库模式与路径后以非交互方式自动装好：

```text
请仔细阅读本仓库的 README.md，按照其中的「Agent 辅助安装协议」帮我完成 sciplot-flow-skill 安装、AgentFigureGallery 联动配置、Python/R 绘图包一键安装以及最终 doctor 体检。请先通过弹窗向我确认图库配置模式（完整图库 / 简易图库 / 已有或离线目录 / 暂不安装）、是否安装 R 绘图包以及是否创建桌面快捷方式，全程严禁运行会阻塞等待键盘输入的交互命令。
```

<details>
<summary><b>Agent 辅助安装协议（供 DeepSeek Harness / Claude Code 读取执行，人类用户无需手动输入）</b></summary>

1. **禁止阻塞调用**：严禁无参运行 `python install.py`（会停在 `input()` 导致超时）；调用 `install.py` **必须携带 `-y` 非交互参数**并通过 CLI 参数传入用户选择。
2. **先探测再弹窗**：先运行 `python scripts/sciplot_cli.py probe` 查看本机已有 Python/Conda、R、代理状态与已有 `AgentFigureGallery` 路径，然后调用 `ask_user_question` 一次性向用户确认：
   - **`AgentFigureGallery` 配置方式**（四选一）：
     - 完整图库（16,341 张，约 1.87 GB）：确认安装路径 `--gallery-dir "<路径>"`，以及是否优先走国内镜像 `--hf-mirror`；
     - 简易图库（仅框架与内置示例图，体积小、保留桌面快捷方式）：加 `--skip-full-pack`；
     - 关联本机已有/离线拷贝目录：传入该目录 `--gallery-dir "<已有路径>"`；
     - 暂不安装图库（无外网环境推荐）：加 `--skip-gallery`（不会生成桌面快捷方式，核心绘图流程照常可用）。
   - **Python 与 R 绘图环境**：确认使用 Conda `sciplot` 还是原生 venv（`--use-venv`）；若检测到本机已装 R，确认一键安装 R 绘图包（`--install-r-pkgs`，组学用户可加 `--r-bioc`）还是跳过（`--skip-r-pkgs`）。
   - **网络与镜像策略**：安装器会自动探测系统/终端代理与 VPN 状态，在官方 PyPI/CRAN 与清华镜像之间择优并在失败时自动回退，通常无需手动指定 `--mirror` 或 `--no-mirror`。
   - **桌面快捷方式**：仅在安装或关联图库时生效，不需要可加 `--no-shortcut`。
3. **执行与自检**：运行组装好的非交互命令（例如完整版 `python install.py -y --gallery-dir "<路径>" --install-r-pkgs`、简易版加 `--skip-full-pack`，或无图库版 `python install.py -y --skip-gallery --skip-r-pkgs`），随后运行 `python scripts/sciplot_cli.py doctor` 验证环境，并提醒用户安装 `dsh-grill-me` 与重启 `dsh web`。

</details>

### 方式 B：手动脚本一键安装

- **Windows**：双击 **`setup.bat`**（或在 PowerShell 运行 `python install.py`）
- **Linux / macOS**：运行 **`bash setup.sh`**（或 `python3 install.py`）

安装器会自动完成：① 复制技能至 `~/.dsh/skills/sciplot-flow-skill`；② 提供 `AgentFigureGallery` 四选一配置（完整版 / 简易版 / 关联本地目录 / 跳过）并按需生成桌面快捷方式；③ 一键创建隔离绘图环境（Conda `sciplot` 或原生 `~/.sciplot-flow-skill/.venv`，若 Conda 源超时自动回退至 `venv`）并安装 `requirements-plot.txt` 全部依赖；④ 检测到本机 R 时一键调用 `scripts/install_r_packages.R` 安装 14 个核心 R 绘图包（含 `ggplot2`、`ggpubr`、`patchwork`、`pheatmap`、`ggrepel`、`ggrastr` 等）；⑤ 运行 `doctor` 全栈体检。

### 网络与镜像自动适配

- **VPN / 代理冲突自愈**：安装器启动时会自动检测环境变量代理、系统代理与全局 TUN 模式，并实测官方源与清华源连通性；开启 VPN 时自动优先走官方 PyPI / CRAN，任一源失败时自动回退至备用源，无需手动改配置。
- **无外网优雅降级**：若选择安装图库但本机无法连接 GitHub，安装器会自动跳过图库与桌面快捷方式，继续完成 `sciplot-flow-skill` 技能与 Python/R 绘图环境配置，不会报错中断。
- **随时补装或升级**：从“无图库”或“简易图库”升级到 16,341 张完整图库，只需重新运行 `python install.py` 选择对应模式即可，无需卸载重装。

<details>
<summary><b>常用安装参数与独立装包命令速查</b></summary>

```bash
# 仅 1 秒极速覆盖更新 Skill 文件与脚本（不动图库和虚拟环境）
python install.py --skip-gallery --skip-plot-env -y

# 非交互安装简易版图库（保留桌面快捷方式，不下载 1.87 GB 大图包）
python install.py -y --skip-full-pack

# 已装好 AgentFigureGallery，仅补装/更新 Skill 与 Python + R 绘图包
python install.py --skip-gallery --install-r-pkgs

# 非交互全装但跳过 R 绘图包安装
python install.py -y --skip-r-pkgs

# 强制走轻量 venv（避开 Conda 源超时）或同时挂载到 Claude Code / Codex
python install.py --use-venv --target both

# 单独一键安装 R 绘图包（国内可加清华镜像；组学热图推荐加 --bioc 安装 ComplexHeatmap）
Rscript scripts/install_r_packages.R --mirror https://mirrors.tuna.tsinghua.edu.cn/CRAN/ --bioc
```

</details>

### 可选增强：安装 `grill-me` 弹窗访谈插件

搭配 `dsh-grill-me` 可在每个决策节点弹出交互选择卡片（未安装该插件，或在 Claude Code / Codex 中使用时，会自动退化为普通多轮文字确认，功能完全不受影响）：

- **Harness 网页端**：`Settings → Plugins → Add Plugin` → 输入 `dsh-grill-me`；
- **命令行**：`dsh plugin install dsh-grill-me`。

---

## 四、从 0 到第一张发表级图：5 步实操全流程

> **重要**：首次安装或更新完技能后，请先**重启一次 `dsh web`**，让 Harness 重新索引 `/sciplot-flow-skill`。

### Step 1：在你的课题项目目录启动 Harness 并初始化文件夹

先 `cd` 进入你准备存放本次作图结果的**当前项目文件夹**，运行 `dsh web`，新建对话并发送：

```text
/sciplot-flow-skill 请在当前目录初始化规范科研作图文件夹。
```

- 如果只是第一次体验，无需准备任何数据，直接发送：
  ```text
  /sciplot-flow-skill 用内置 demo 在当前目录试跑一遍完整流程，带我体验零代码体检、画廊选图和独立出图。
  ```

### Step 2：按数据体量就位文件

智能体会调用 `sciplot_cli.py init` 在当前目录建好 `01_raw_data/`、`02_plot_data/`、`03_figures_work/` 并弹出等待卡片（不超时）：

- **常规实验表（`< 50 MB`）**：把原始表放入当前目录的 `01_raw_data/`（只读保护），或把整理好的干净表放入 `02_plot_data/`；
- **大型单细胞/多组学数据（`.rds` / `.RData` / `.h5ad` / 导出目录）**：**不要拷贝大文件**，直接在对话里粘贴它原本所在的只读路径即可。

### Step 3：零代码数据体检与口径确认

回到弹窗点“数据已就位”，智能体自动运行 `sciplot_cli.py probe` 和 `sciplot_cli.py inspect`（多文件目录先跑零内存 `scan-dir`），把体检结果整理成清晰卡片：

- 常规表会列出各组样本量 `n`、全 0 列、脏字符（如 `<0.01`/未检出）、正态性结果、高相关混杂预警及推荐统计方法；
- 组学/单细胞会列出维度、Seurat v5 `Assay5/Layers` 分层状态、差异基因/代谢物计数或反库污染预警。
  你在弹窗中勾选确认清洗口径、分组顺序、统计检验及绘图语言（Python / R）。

### Step 4：逛本地图库挑风格（支持“AI 启动”或“桌面快捷方式先选”）

- **方式 1（由 AI 启动）**：智能体根据数据推荐 2～4 种标准图型，弹窗确认后自动打开 `http://127.0.0.1:8765/` 并暂停等待（SSH 远程服务器自动提示端口转发命令）；
- **方式 2（桌面快捷方式先逛）**：日常写论文时也可随时先双击桌面的 **「Open SciPlot Gallery」** 提前挑图，之后进 Harness 直接让它扫描今日已选会话（详见下方 [场景 3](#场景-3日常高频通过桌面快捷方式先选图再进-harness-一键调用)）。

> **⚠️ 选图关键避坑**：在浏览器画廊看中某张参考图时，**务必点击卡片上的 `Select` 按钮（紫色选中态）**——不要只点 `Like`！只有点过 `Select` 的参考图才会被导出进 `reference_bundle.json`。如切换了多种图型忘了之前的 Session ID，回到 Harness 点“我已选好”，工具会自动调用 `gallery sessions --today` 找回今天所有点过 `Select` 的会话。

- **方式 3（未安装图库 / 纯离线模式）**：无需启动画廊，直接在对话框里**拖入 1–2 张目标期刊论文配图**作为排版与配色参考，或直接告知智能体跳过画廊、使用内置顶刊色板（如 Nature / Science / Lancet / Okabe-Ito 色盲友好色板）进入出图。

### Step 5：独立脚本出图、精修与审美记忆沉淀

1. 智能体在当前目录的 `03_figures_work/fig_work_<时间戳>_<任务名>/` 下自动归档：若数据需清洗或从大对象提取，先写 `scripts/00_extract_plot_data.*` 导出轻量 CSV 到 `02_plot_data/`；再为每种图型各自独立编写 `01_*.py/.R`、`02_*.py/.R`，同步输出 **300 DPI PNG + 可编辑矢量/混合栅格化 PDF + 实时计算统计表 `audit/stats_*.csv` + 环境快照**。
2. 出图后会自动执行印刷级视觉自检（字号底线、UMAP 留白与去重图例、高亮点密度、Marker 行标准化）。
3. 你可以直接针对生成的 PNG 提出精修意见（因为绘图脚本只读轻量 CSV，改配色/字号/标注基因只需几秒重出）；最终满意后，在收尾弹窗选择 **`approve`**，将本次终稿反馈回 `AgentFigureGallery` 沉淀为你的个人审美记忆（`~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`）。

---

## 五、典型科研场景指令模板

> **使用提示**：以下指令均默认你已在**目标作图项目文件夹（当前目录）**中启动 `dsh web`；使用前请将尖括号 `<...>` 内的提示文字**替换为你的真实文件名或本机路径**。

### 场景 0：新项目第一步 —— 在当前目录一键建规范文件夹

```text
/sciplot-flow-skill 请以当前目录作为项目根目录，先帮我初始化规范的科研作图文件夹（01_raw_data / 02_plot_data / 03_figures_work），等我放入数据后再继续。
```

### 场景 1：常规实验 / 临床 / 代谢组表格（数据已放入当前目录）

```text
/sciplot-flow-skill 以当前目录作为项目根目录，原始表已放在 01_raw_data/<替换为你的数据文件名.xlsx>，请先零代码体检数据（检查缺失、全0列、异常值与统计分布），再弹窗带我去画廊挑选合适的图型风格，各自独立脚本出图并归档核查表。
```

### 场景 2：单细胞 Seurat v5 下游发表级多面板重绘（推荐工作流）

单细胞上游分析（质控、SCTransform/Harmony 整合、聚类注释）完成后，除了直接把 `.rds` / `.RData` 目录路径交给 `sciplot-flow-skill`，**最推荐在你的上游注释脚本末尾顺手加以下 10 行交接代码**导出轻量套装（`scan-dir` 会自动识别为 `exported_scrna_bundle`，后续复刻 Nature/Berens 多面板图无需反复加载数 GB `.RData`/`.rds`，迭代调图仅需几秒）：

```r
# ---- 单细胞 Seurat v5 上游交接片段 (Handoff Snippet) ----
export_dir <- "<替换为你的导出目录路径，如 results/annotated_export_for_plot>"
dir.create(export_dir, recursive = TRUE, showWarnings = FALSE)

DefaultAssay(seurat_obj) <- "RNA"
seurat_obj[["RNA"]] <- JoinLayers(seurat_obj[["RNA"]])  # Seurat v5 合并分层

counts <- LayerData(seurat_obj, assay = "RNA", layer = "counts")
Matrix::writeMM(counts, file.path(export_dir, "counts.mtx"))
write.csv(rownames(counts), file.path(export_dir, "genes.csv"), row.names = FALSE)
write.csv(colnames(counts), file.path(export_dir, "barcodes.csv"), row.names = FALSE)
write.csv(seurat_obj@meta.data, file.path(export_dir, "metadata.csv"), row.names = TRUE)
write.csv(as.data.frame(Embeddings(seurat_obj, "umap")), file.path(export_dir, "umap_embeddings.csv"), row.names = TRUE)
```

随后在你的作图项目文件夹（当前目录）启动 Harness 并发起重绘：

```text
/sciplot-flow-skill 以当前目录作为项目根目录，请先初始化规范文件夹；我的单细胞上游结果目录（只读引用，严禁拷贝大文件）位于 <替换为你的上游分析结果文件夹绝对路径>，请先用 scan-dir 扫描其中的轻量化套装或 .rds/.RData 清单，再按我在画廊选中的参考图提取目标 Marker 并绘制多面板单细胞图谱（开启混合栅格化 PDF）。
```

### 场景 3：日常高频 —— 通过桌面快捷方式先选图，再进 Harness 一键调用

1. 先双击桌面的 **「Open SciPlot Gallery」**，在浏览器自由浏览 16,341 张参考图，对心仪风格点击 **`Select`**（支持跨图型多选，无需记住 Session ID）；
2. 切到你的课题项目目录启动 `dsh web`，直接发送：

```text
/sciplot-flow-skill 以当前目录作为项目根目录，我刚才已经通过桌面快捷方式在本地图库里选好参考图（点过 Select）了，请先用 gallery sessions --today 扫描我今天选中的参考图会话，并结合我放在 01_raw_data/<替换为你的数据文件名.xlsx> 的数据（或外部只读路径 <替换为外部路径>）直接按选中风格独立脚本出图。
```

### 场景 4：未安装 `AgentFigureGallery` —— 喂参考截图或内置顶刊风格直出

*(适合跳过图库或纯内网环境：可同时把 1–2 张目标期刊论文截图拖入对话框)*

```text
/sciplot-flow-skill 以当前目录作为项目根目录，原始表在 01_raw_data/<替换为你的数据文件名.xlsx>。本机未安装 AgentFigureGallery，请跳过本地画廊步骤，先完成零代码数据体检与需求对齐，再参考我上传的截图风格（或直接使用 Nature/NPG 期刊配色与排版规范）独立脚本出图并归档核查表。
```

---

## 六、内置 CLI 速查与核查归档结构

> **路径提示**：以下命令假设你当前位于 `sciplot-flow-skill` 仓库根目录；若你位于自己的课题项目目录，请将 `scripts/sciplot_cli.py` 替换为 `~/.dsh/skills/sciplot-flow-skill/scripts/sciplot_cli.py`（Windows PowerShell 用 `"$env:USERPROFILE\.dsh\skills\sciplot-flow-skill\scripts\sciplot_cli.py"`）。Linux/macOS 如提示 `python` 未找到，请改用 `python3`。

```bash
python scripts/sciplot_cli.py init --root .                                  # 在当前目录初始化规范工作区
python scripts/sciplot_cli.py doctor                                         # 全栈环境体检
python scripts/sciplot_cli.py scan-dir "<替换为你的组学结果文件夹路径>"         # 零内存扫描多 .rds/.RData/.h5ad 目录与轻量化套装
python scripts/sciplot_cli.py inspect examples/demo_dirty_data.xlsx          # 零代码数据体检（表格/多组学/.h5ad/.rds/.RData）
Rscript scripts/inspect_rds.R "<替换为你的.rds或.RData文件路径>"            # 独立运行零依赖 Base-R 体检脚本
python scripts/sciplot_cli.py gallery sessions --today                       # 找回今天所有点过 Select 的画廊会话
python scripts/sciplot_cli.py shortcut                                       # 按本机实际图库路径生成/刷新桌面快捷方式
```

自动生成的科研核查目录树（位于当前项目目录下）：

```text
./ (当前项目根目录)
├── 01_raw_data/                          # 常规原始表（只读，绝不覆写；>50MB 组学对象原地只读引用不拷贝）
├── 02_plot_data/                         # 清洗或解耦提取后的轻量作图 CSV
└── 03_figures_work/
    └── fig_work_<YYYYMMDD_HHMM>_<任务简称>/
        ├── data_snapshot_info.md         # 数据只读路径、SHA-256（或快速指纹）与样本/细胞规模
        ├── references/                   # 选中的 AgentFigureGallery reference_bundle_*.json 溯源副本
        ├── scripts/                      # 00_extract_plot_data.* 与严格独立的 01_*.py/.R、02_*.py/.R
        ├── figures/                      # 300 DPI PNG + 可编辑矢量/混合栅格化 PDF
        └── audit/                        # 实时统计表 stats_*.csv、依赖版本快照与 RUN_LOG.md
```

---

## 七、高频避坑 FAQ

| 常见问题                                                                 | 原因与一行解决方式                                                                                                                                                                                                             |
|:------------------------------------------------------------------------ |:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **没有安装 `AgentFigureGallery`（或未连接外网），这个 Skill 还能用吗？** | 完全可以。`AgentFigureGallery` 仅提供本地画廊与一键 `Select` 参考图联动；未安装时，直接在对话中拖入 1–2 张目标期刊论文配图作为参考，或指定内置期刊色板（NPG / Science / Lancet / Okabe-Ito）即可完整跑通统计分析与发表级出图。 |
| **为什么安装完成后桌面没有出现「Open SciPlot Gallery」快捷方式？**       | 该快捷方式仅在成功安装完整版、简易版或关联了有效本地图库目录（且未加 `--no-shortcut`）时生成。若选择了跳过图库，或因网络受限导致图库克隆自动跳过，则不会生成图标；待网络就绪后重跑 `python install.py` 即可补建。              |
| **`conda create -n sciplot` 报 `ReadTimeoutError`**                      | 开启系统代理同时 `.condarc` 配了清华源，清华镜像会限流海外代理节点。解决：绕过清华源直接执行 `conda create -n sciplot python=3.11 -c conda-forge --override-channels -y`，或安装时加 `--use-venv` 改用原生虚拟环境。           |
| **不想新建 `sciplot`，想复用已有 Conda 环境**                            | 先跳过建环境运行 `python install.py --skip-gallery --skip-plot-env -y`，再编辑 `~/.sciplot-flow-skill/config.json` 写入 `{"conda_env": "<替换为你的已有环境名>"}`，跑 `sciplot_cli.py doctor` 变绿即可。                       |
| **装完在 Harness 里搜不到 `/sciplot-flow-skill`**                        | 新安装的 Skill 需要重启客户端才能刷新斜杠索引。彻底关掉并重新启动一次 `dsh web` 即可。                                                                                                                                         |
| **浏览器选完参考图，导出参考包却提示空**                                 | 在图库页面只点了 `Like` 没点 **`Select`**。切回浏览器点亮目标图卡片的 `Select` 按钮后再点继续。                                                                                                                                |
| **Linux 远程服务器打不开 `http://127.0.0.1:8765/`**                      | 在本地电脑终端建立 SSH 端口转发：`ssh -L 8765:127.0.0.1:8765 <用户名>@<服务器IP>`，然后用本地浏览器打开即可。                                                                                                                  |
| **Linux 画中文表头出现方块（豆腐块）**                                   | 系统缺少 CJK 字体。Ubuntu/Debian 执行 `sudo apt install -y fonts-noto-cjk` 并清空 `~/.cache/matplotlib`，或直接映射为英文发表标签。                                                                                            |

---

## 致谢与 License

- 视觉参考检索、画廊交互与个人审美记忆能力基于 **[Dsadd4/AgentFigureGallery](https://github.com/Dsadd4/AgentFigureGallery)**（MIT License）。
- 本项目采用 [MIT License](LICENSE) 开源，欢迎提 Issue 与 PR。