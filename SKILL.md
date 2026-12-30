---
name: sciplot-flow-skill
description: 科研发表级作图总控技能 (v1.0.0)。定位为“常规实验小表一站式出图 + 复杂单细胞/多组学下游发表级重绘引擎”。内置确定性 CLI (`sciplot_cli.py`) 与独立 Base-R 体检脚本 (`inspect_rds.R`)，免去模型每次手写读表/体检/环境探测/会话管理代码；原生支持常规表、Bulk RNA-seq、Seurat v5/v4 (`.rds`/`.RData`/`.rda`)、`.h5ad`、已导出的轻量化单细胞套装 (`exported_scrna_bundle`)、代谢组/脂质组、蛋白质组/修饰组、微生物组及临床生存/森林图/ML 评测；采用 `grill-me` 弹窗分轮对齐（`ask_user_question`，未装插件时自动降级为多轮文字确认）；可选联动任意路径安装的 AgentFigureGallery（支持完整 16,341 张图库、简易图库、`LIVING_STYLE_GUIDE.md` 与 `feedback` 闭环；未安装图库时亦支持直接上传期刊参考截图或使用内置顶刊色板独立运行），严格执行多图型独立出图、印刷级视觉自检与科研核查归档。
---

# 科研发表级作图与代码核查工作流 (`sciplot-flow-skill` v1.0.0)

> **内置确定性工具路径**：`<SKILL_DIR>/scripts/sciplot_cli.py`（及 `.rds`/`.RData`/`.rda` 专项体检脚本 `<SKILL_DIR>/scripts/inspect_rds.R`，`<SKILL_DIR>` 为本 `SKILL.md` 所在目录，如 `~/.dsh/skills/sciplot-flow-skill`）。一切环境探测、目录扫描、数据体检、图库会话与核查快照均优先调用 `sciplot_cli.py`。

---

## 核心铁律（全程必须遵守）

1. **强制 `grill-me` 弹窗对齐，严禁盲猜抢跑**：
   - 所有人工决策点（项目根目录、多 `.rds`/`.RData`/多文件勾选、清洗/提取规则、参考图与图型、绘图语言、统计方案、终稿筛选）必须调用 `ask_user_question` 弹出选择卡片（首项标 `(Recommended)`）。
   - 等待外部操作（放数据、浏览器挑图、上传参考截图）的弹窗必须设置 `timeout: -1`；严禁将超时视为同意。
   - **无插件降级**：若当前客户端未安装 `dsh-grill-me`（无 `ask_user_question` 工具），自动降级为结构化多轮文字选项等待用户回复，严禁跳过对齐直接盲画。
2. **零样板代码体检（禁止现写读表/探环境脚本）**：
   - **禁止**让模型手写一次性 `pandas`/`openpyxl`/`readRDS`/`load` 代码去读表头、查缺失值、算 SHA-256 或检查环境。
   - 面对包含多个 `.rds`/`.RData`/`.h5ad`/数据表的文件夹，**先运行 `sciplot_cli.py scan-dir <目录>`（零内存消耗）**：
     - 若返回 `detected_scrna_bundles`（检测到已导出的 `metadata.csv` + `*_embeddings.csv` + 可选 `counts.mtx` 轻量化套装），**优先直接读取该轻量化套装**，跳过反复加载大型 `.rds`/`.RData`！
     - 否则弹窗列出文件体积与时间，请用户勾选本次目标主图所需的 1～2 个文件，再仅对勾选文件执行 `sciplot_cli.py inspect`（`.rds`/`.RData`/`.rda` 自动调度独立零依赖 `scripts/inspect_rds.R`，默认超时 300s，超大文件可加 `--timeout 600`）。
3. **大规模多组学与单细胞数据 4 层硬规范**（当 `inspect` 返回 `large_omics_tabular`、`single_cell_object`、`r_binary_object` 或命中 `exported_scrna_bundle` 时强制生效）：
   - **明确上游分工**：本技能作为复杂单细胞/多组学的**下游发表级重绘与多面板排版引擎**，不替代上游质控、去双细胞、整合与细胞注释。
   - **禁止大文件重复拷贝**：`>= 50 MB` 的矩阵或 `.rds`/`.RData`/`.h5ad`/`.mtx` 原始对象**严禁复制进 `01_raw_data/`**，仅在 `data_snapshot_info.md` 登记外部只读绝对路径与快速指纹 (`fast_head_tail_4mb_sha256`)。
   - **强制“数据提取”与“可视化”解耦**：绝不在绘图脚本里反复加载几 GB 的 Seurat v5 / AnnData 对象或把完整稀疏矩阵转成 dense 爆内存！先写独立提取脚本 `scripts/00_extract_plot_data.R`（或 `.py`），仅把当前目标图所需的轻量表（UMAP 坐标+注释、目标基因/Marker 表达汇总、差异基因/代谢物表、菌群相对丰度 Top 10 表等，通常 `< 5 MB`）导出至 `02_plot_data/`，随后所有绘图脚本只读轻量 CSV 实现秒级迭代调图。
   - **Seurat v5 `Assay5` 分层安全门禁**：若 `inspect` 返回 `has_unjoined_seurat_v5_layers == true`，提取脚本在提取表达量或计算 Marker 前，必须显式调用 `JoinLayers(obj[[assay]])` 或按指定 `layer` 提取。
   - **矢量 PDF 防卡死混合栅格化**：散点数量 `>= 5,000`（单细胞 UMAP/t-SNE、全基因组/全代谢组火山图）或高密度热图，导出可编辑 PDF 时**必须开启混合栅格化**——Python 散点层加 `rasterized=True`（坐标轴、文字、图例保持矢量，点云以 300–600 DPI 栅格化）；R 使用 `ggrastr::geom_point_rast(dpi = 300)`（高密度热图用 `ComplexHeatmap(..., use_raster = TRUE, raster_quality = 4)`）。
   - **各组学特异质控门禁**：
     - **代谢组/脂质组**：关注 `VIP` + `FC/log2FC` + `p/FDR` 三重阈值、保留 `QC` 混样列做 PCA 质控展示、弹窗确认 80% 规则缺失过滤与标准化口径；
     - **蛋白质组/修饰组**：若 `decoy_or_contaminant_rows > 0`，强制在 `00_clean_data` 中剔除 `REV__`/`CON__` 反库与污染条目并记录过滤数量；
     - **微生物组**：结合稀疏度与相对丰度/计数尺度，堆叠图聚合展示 Top 10 菌属 + `Others`；
     - **临床生存/森林图**：KM 曲线附 Risk Table 与 Log-rank P 值；森林图 HR/OR 采用对数 X 轴并标出参考虚线 `=1`。
4. **零硬编码路径、虚拟环境稳定调用 & 图库可选降级**：
   - 严禁硬编码图库路径（如 `D:\AI_Tools\`），一律以 `sciplot_cli.py probe` 返回的实际路径为准。
   - **`AgentFigureGallery` 为可选增强模块**：若 `probe` 返回 `gallery.installed == false`（或用户明确跳过本地画廊），**严禁报错中断或强行调用 `sciplot_cli.py gallery ...`**，自动无缝降级为“用户上传参考截图 / 内置顶刊色板”模式完成全流程。
   - 严禁跨命令使用 `conda activate`；严格用 `probe` 返回的 `python.recommended_cmd`（如 `conda run --no-capture-output -n sciplot python` 或 `SCIPLOT_PYTHON`）执行 Python 脚本。
   - **R 按需显隐**：仅当 `probe` 返回 `r.available == true` 时在弹窗中展示 R (`ggplot2`) 选项；若为 `false`，全程不提 R。
5. **中文字体防豆腐块**：若 `inspect` 返回 `contains_chinese_labels == true`，优先配置 `probe` 返回的 `cjk_fonts.recommended_font`（并设 `axes.unicode_minus = False`）；若无可用 CJK 字体，弹窗询问是否映射为英文发表标签。
6. **多图型严格独立出图 + 印刷级视觉自检门禁**：选定多个图型或风格时，严格逐一独立写脚本、独立出图、独立存统计/特征核查 CSV；每张 PNG 须通过 `sciplot_cli.py check-image` 及下方多模态视觉自检清单后方可交付。

---

## 阶段 0：项目根目录初始化与多文件 / 轻量化套装分流

1. **内置 Demo 30 秒试跑通道**：若用户说“用内置 demo 试跑”，直接以 `<SKILL_DIR>/examples/demo_dirty_data.xlsx` 为原始数据，在当前目录下建 `./sciplot_flow_demo/` 作为项目根目录。
2. **初始化项目根目录 (`PROJECT_ROOT`)**：
   - 已指定路径直接执行 `python <SKILL_DIR>/scripts/sciplot_cli.py init --root "<PROJECT_ROOT>"`；未指定则弹窗确认。
3. **数据就位与多 `.rds`/`.RData` 零内存分流**：
   - **用户提供了一个包含多个 `.rds`/`.RData` 或组学导出文件的外部目录**：**绝不要逐个 `inspect`！** 先运行：
     ```bash
     python <SKILL_DIR>/scripts/sciplot_cli.py scan-dir "<DATA_DIR>"
     ```
     - 若返回 `detected_scrna_bundles` 非空，在弹窗中优先推荐直接读取该轻量化套装（只对 `metadata.csv` 与 `*_embeddings.csv` 做体检，无需加载 `.rds`/`.RData`）；
     - 否则呈现文件体积与修改时间，请用户勾选本次目标主图所需的 **1～2 个文件**。
   - **目录为空且未提供外部路径**：展示 `01_raw_data/` 与 `02_plot_data/` 路径，调用 `ask_user_question`（`timeout: -1`）暂停等待：
     - `已将干净/轻量作图数据放入 02_plot_data/，开始体检并作图 (Recommended)`
     - `已将原始实验表放入 01_raw_data/，请先体检并清洗导出至 02_plot_data/`
     - `我要重绘大型多组学/单细胞数据（.rds / .RData / .h5ad / 轻量化导出目录），将直接提供外部只读路径`
     - `仅初始化目录，稍后再画`
   - **单个外部文件路径**：常规表格（`< 50 MB`）弹窗询问是否复制到 `02_plot_data/` 或 `01_raw_data/`；大型组学文件（`>= 50 MB` 或 `.rds`/`.RData`/`.rda`/`.h5ad`）**默认原地只读引用**。

---

## 阶段 1：零代码一键环境探测与数据体检

依次运行两条确定性命令（严禁手写临时读表代码）：

```bash
python <SKILL_DIR>/scripts/sciplot_cli.py probe
python <SKILL_DIR>/scripts/sciplot_cli.py inspect "<DATA_FILE_PATH>"
```
*(多 Sheet Excel 可加 `--sheet "<SHEET_NAME>"`；3 GB 以上大型 `.rds`/`.RData` 可加 `--timeout 600`。)*

从返回的紧凑 JSON 读取：
- **环境与个人审美记忆**：`python.recommended_cmd`、`r.available`、`gallery.installed`/`pack_status`/`candidate_total`/`living_style_guide`、`cjk_fonts.recommended_font`。若 `gallery.living_style_guide` 存在，立即读取 `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md` 融入本次审美偏好。
- **体检结论**：区分 `standard_tabular`（常规实验/临床/生存/森林/ML）与 `large_omics_tabular` / `single_cell_object` / `r_binary_object`（转录组、Seurat v5/v4 `.rds`/`.RData`、SCE、DESeq2、clusterProfiler、phyloseq、代谢组、蛋白组、微生物组），提取核心预警与推荐图型。

---

## 阶段 2：`grill-me` 风格弹窗分轮对齐

### 第 1 轮对齐：参考图来源、清洗/提取口径与语言选择
调用 `ask_user_question` 确认核心边界：
- **Q1（参考图 / 风格来源）**：
  - 当 `gallery.installed == true` 时（如 `pack_status == "full_public_ready"` 标注 `16,341 张完整图库`，否则标注 `本地简易图库`）提供：
    - `还没选图，推荐图型并打开本地科研图库画廊让我挑 (Recommended)`
    - `已选好，扫描今日已选会话或由我提供 Session ID`
    - `跳过本地图库，我将直接上传 1–2 张目标期刊截图作为参考`
    - `跳过图库，直接使用内置顶刊配色模板（Nature/NPG / Science / Lancet / Okabe-Ito）`
  - 当 `gallery.installed == false` 时（**不要报错，简短提示后续可重跑 `install.py` 补装即可**）提供：
    - `直接使用内置顶刊配色模板（Nature/NPG / Science / Lancet / Okabe-Ito）并由我勾选拟绘图型 (Recommended)`
    - `我将直接上传 1–2 张目标期刊论文配图作为视觉参考（模型解析其布局、字号与配色后重绘）`
- **Q2（数据体检与处理口径确认）**：
  - 常规表模式：引用各组 `n`、多 Sheet 提示、全 0 列/脏字符/高相关混杂预警与推荐统计检验族，确认清洗口径与分组顺序。
  - 组学/单细胞模式：引用自动识别出的原型与预警（如 Seurat v5 未合并 `Layers` 提醒、`.RData` 内主对象名、代谢组 `QC` 列与 VIP 阈值、蛋白组 `REV__/CON__` 反库数量、微生物组稀疏度），让用户确认提取目标子集（细胞分群列、Marker 基因/代谢物列表、阈值）并采用“解耦提取轻量 CSV → 独立绘图 + 混合栅格化 PDF”方案（Recommended）。
- **Q3（按需显示）**：
  - 仅 `r.available == true` 且未指定语言时询问 Python 还是 R（`.rds`/`.RData` 对象默认推荐先用 R 提取，绘图按参考图原生语言或用户偏好选 Python / R）。
  - 含中文标签且缺 CJK 字体时，询问是否映射为英文发表标签。

### 第 2 轮对齐：视觉风格与目标图型确定（按 Q1 选择三选一）
- **分支 A（打开本地 `AgentFigureGallery` 画廊现挑，仅 `gallery.installed == true`）**：结合数据原型与 `references/plot_types_guide.md` 推荐 2～4 种标准 `plot_type` 弹窗多选 → 运行 `python <SKILL_DIR>/scripts/sciplot_cli.py gallery open --plot-types <t1> <t2> --limit 50` → 展示 `http://127.0.0.1:8765/`（SSH 附转发命令）与各 Session ID → 立即调用 `ask_user_question`（`timeout: -1`）暂停等待。
- **分支 B（读取本地画廊已选会话，仅 `gallery.installed == true`）**：运行 `python <SKILL_DIR>/scripts/sciplot_cli.py gallery sessions --today` 自动列出今天全部带 `Select` 记录的会话，弹窗多选确认。
- **分支 C（无图库 / 跳过画廊：参考截图或内置顶刊色板模式）**：
  - 若用户选择**上传期刊参考截图**且尚未附带图片，调用 `ask_user_question`（`timeout: -1`）请用户在对话中拖入参考图或粘贴本地图片路径；收到后先提炼该参考图的图型结构、色板 HEX、坐标轴风格、显著性标注方式与字号层级向用户简要确认；
  - 若用户选择**内置顶刊色板**，结合数据原型与 `references/plot_types_guide.md` 弹窗请用户多选 1～3 种拟绘图型，并确认目标色板（`Nature / NPG`、`Science / AAAS`、`Lancet`、`Okabe-Ito 色盲友好` 或自定义色板）与栏宽（单栏 85 mm / 双栏 175 mm）。

### 第 3 轮对齐：多图型 / 多风格独立出图确认（>= 2 个图型或参考图时触发）
- `每种图型/风格各自独立写脚本、独立出图与核查表，方便横向筛选 (Recommended)`
- `各自独立出图，同时额外拼装一张多子图组合总图 (Panel A/B/C...)`

---

## 阶段 3：规范化核查归档、独立出图与印刷级视觉自检

1. **创建任务核查目录**：`python <SKILL_DIR>/scripts/sciplot_cli.py make-task-dir --root "<PROJECT_ROOT>" --name "<task_slug>"`。
2. **导出参考溯源与环境快照**：
   - **图库模式（仅当本次使用了 `AgentFigureGallery` 且存在已选会话）**：执行 `python <SKILL_DIR>/scripts/sciplot_cli.py gallery bundle --sessions <id1> <id2> --out-dir "<TASK_DIR>/references"`；
   - **无图库参考截图模式**：将用户提供的参考截图复制一份（或记录路径）至 `<TASK_DIR>/references/`，并在 `<TASK_DIR>/references/style_spec.md` 中记录提炼的色板 HEX、布局与排版规范；
   - **无图库内置色板模式**：跳过 `gallery bundle`，在 `<TASK_DIR>/references/style_spec.md` 中注明所选期刊配色模板与栏宽参数；
   - 运行 `python <SKILL_DIR>/scripts/sciplot_cli.py audit-env --out "<TASK_DIR>/audit/environment_versions.txt" --lang <python|r>`；
   - 写入 `<TASK_DIR>/data_snapshot_info.md`（源数据只读路径、指纹与模式、修改时间、维度与样本/细胞规模）。
3. **前置清洗或组学解耦提取（按需）**：编写 `scripts/00_clean_data.py` 或 `scripts/00_extract_plot_data.R/.py` 导出轻量干净 CSV 至 `<PROJECT_ROOT>/02_plot_data/`，并记录过滤/提取摘要至 `audit/extraction_summary.csv`。
4. **独立编写并运行绘图脚本**：
   - 按序号命名：`scripts/01_<plot_type>_<style>.py`（或 `.R`）；顶部集中配置相对路径 `PROJECT_ROOT = Path(__file__).resolve().parents[3]`、`DATA_PATH`、`GROUP_ORDER`、`PALETTE`、`RANDOM_SEED = 42` 及参考来源（图库参考图 ID、参考截图文件名或内置期刊色板名）；
   - 统计量或组学筛选汇总由代码实时计算并落盘至 `audit/stats_01_*.csv` / `audit/plotted_features_01_*.csv`；
   - Python 必设 `pdf.fonttype = 42`、`ps.fonttype = 42`、`axes.unicode_minus = False`，高密度散点（`>= 5,000` 点）加 `rasterized=True`，双导出 `300 DPI PNG` + `PDF`；
   - R 使用 `ggsave(..., device = cairo_pdf)` 或 `svglite`，高密度散点用 `ggrastr::geom_point_rast(dpi = 300)`，高密度热图用 `ComplexHeatmap(..., use_raster = TRUE)`；
   - 逐一运行确认退出码 `0` → 运行 `sciplot_cli.py check-image "<PNG_PATH>"` → 记录 `audit/RUN_LOG.md`。
5. **印刷级多模态视觉自检清单（模型支持看图时强制逐条核查，不达标当场修正重跑）**：
   - **① 印刷字号底线**：按期刊双栏（175 mm）或单栏（85 mm）实际缩印尺寸评估，坐标轴刻度、基因名与图例字号不可过小（建议等效印刷 ≥ 6–7 pt），无文字重叠、截断或中文字体方块。
   - **② UMAP 紧凑度与零重复图例框**：合理裁剪极端离群小群造成的过大空白；彩色圆角胶囊标签直接贴近参考面板（如 Panel c）对应细胞岛，严禁在多联拆分 UMAP（如 All / Control / Treatment）中重复粘贴相同的大类图例框。
   - **③ 前景高亮点密度与分布锚点**：在高密度 UMAP 叠加黑色/高亮前景点（如基因阳性细胞）时，须控制点径与透明度（如 `s=0.8~1.5, alpha=0.5~0.65`）或采用高表达阈值（`> 中位数` / `Top 25%`），避免黑点糊满整个细胞岛掩盖组间差异；在抖动单细胞表达条带（Panel b）上叠加清晰的中位数/均值汇总锚点横线。
   - **④ 多面板高度配比与 Marker 点图标准化**：多面板拼图中，含 20+ 基因的 Marker 点图/热图必须分配充足纵向高度（防止压缩成细条导致基因名难以辨认），并对表达颜色做按基因行标准化（Row-scaled / Min-Max 0–1）以保持各大类清晰对比。

---

## 阶段 4：成果汇报、终稿筛选与审美记忆沉淀

1. 汇总全部独立版本（序号、图型/风格、脚本、PNG/PDF 路径、关键统计/组学汇总结论）。
2. 调用 `ask_user_question` 弹出终稿决策卡片（微调 1 版 / 补画其他图型 / 拼装多子图 / 满意结束；仅当 `gallery.installed == true` 时附带“批准终稿并回传审美记忆”选项）。
3. 若用户同意沉淀审美记忆且 `gallery.installed == true`，执行：
   ```bash
   python <SKILL_DIR>/scripts/sciplot_cli.py gallery feedback --figure "<FINAL_PNG_PATH>" --verdict approve
   ```