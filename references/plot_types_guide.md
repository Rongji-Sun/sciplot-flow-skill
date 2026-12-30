# AgentFigureGallery 10 大科研图型速查表（多组学与临床全谱系）

调用 `sciplot_cli.py gallery open --plot-types <图型>` 时，严格使用下表标准 `plot_type` 名称：

| 标准 `plot_type` 名称 | 适用数据关系与研究目的 | 典型科研场景（常规 / 转录组 / 代谢 / 蛋白 / 微生物 / 临床 / ML） | 推荐默认绘图包 |
| :--- | :--- | :--- | :--- |
| `box_violin_distribution` | 多组连续数值分布对比（高分期刊首选，保留个体样本点） | 湿实验组间差异、单细胞 Marker 表达小提琴图、关键代谢物/蛋白定量对比、微生物组 Alpha 多样性 | Python: `seaborn` + `statannotations`；R: `ggplot2` + `ggpubr` |
| `bar_chart` | 分类计数、占比、排序或均值±误差棒汇总 | 检出率排序、单细胞亚群比例堆叠图、微生物门/属相对丰度堆叠图、代谢物 VIP 棒棒糖图、GO/KEGG 条形图 | Python: `matplotlib`/`seaborn`；R: `ggplot2` |
| `line_chart` | 随时间、剂量、伪时间或阈值变化的趋势 | 时间/季节趋势、**Kaplan-Meier 生存曲线**、**ROC/PR 曲线**、拟时序曲线、GSEA 富集曲线、MD 轨迹 RMSD/RMSF | Python: `matplotlib`/`seaborn`；R: `ggplot2` |
| `scatter_plot` | 双变量相关性、回归、双/三重阈值筛选或效应值森林图 | 双变量回归与偏相关残差图、**转录组/代谢/蛋白火山图 (Volcano)**、MA 图、通路 Impact 气泡图、**Cox/Logistic 森林图** | Python: `seaborn`/`matplotlib` (`rasterized=True`) + `adjustText`；R: `ggplot2` + `ggrastr` + `ggrepel` |
| `heatmap_matrix` | 二维矩阵强弱分布与层次聚类 | 多指标相关性聚类热图、Top-N 差异基因/代谢物/蛋白表达热图、单细胞 Marker 点图、菌群-代谢物关联热图、ML 混淆矩阵 | Python: `seaborn.clustermap`；R: `pheatmap` / `ComplexHeatmap` (`use_raster=TRUE`) |
| `embedding_plot` | 高维特征的二维降维分群 | **单细胞 UMAP / t-SNE / FeaturePlot**、Bulk RNA-seq/代谢组/蛋白组 PCA/OPLS-DA 得分图、微生物组 PCoA/NMDS | Python: `matplotlib` (`rasterized=True`)；R: `ggplot2` + `ggrastr` |
| `spatial_map` | 带地理或组织空间坐标的分布特征 | 监测站点地理分布图、空间转录组切片坐标表达热图 | Python: `matplotlib`/`geopandas`；R: `ggplot2` + `sf` |
| `benchmark_performance` | 多模型、多算法、多指标横向评测 | 机器学习模型多指标对比、特征重要性 / SHAP 汇总、消融实验对比 | Python: `matplotlib`/`seaborn`；R: `ggplot2` |
| `microscopy_panel` | 显微成像/染色图多通道排布与局部放大 | 免疫荧光、HE/IHC 组织切片、类器官成像面板排版 | Python: `matplotlib` + `PIL`；R: `patchwork` |
| `multi_panel_figure` | 多张不同图型组合为完整论文主图 | Fig. 1A/B/C/D 跨图型排版、统一字号与配色对齐 | Python: `matplotlib.gridspec`；R: `patchwork`/`cowplot` |

## 选型与统计防踩坑原则
1. **常规连续变量分组比较**：除计数/占比外，优先选 `box_violin_distribution`（箱线/小提琴图叠加散点）。
2. **常规表格统计检验**：
   - 2 组独立连续数据：正态方差齐用 Student's t-test，方差不齐用 Welch's t-test；非正态、含零值或小样本用 Mann-Whitney U。
   - 3 组及以上：正态方差齐用 ANOVA + Tukey/Dunnett；非正态/右偏用 Kruskal-Wallis + Dunn（BH/Bonferroni 校正）。
   - 相关性：右偏、含 0 值或离群点优先用 Spearman 秩相关，高相关变量对需排查稀释/基线混杂（偏相关/分层）。
3. **多组学与大样本铁律**：
   - **转录组 / 单细胞**：散点 `>= 5,000` 必须混合栅格化（Python `rasterized=True` / R `ggrastr::geom_point_rast(dpi=300)`）；火山图仅标 Top 10–20 核心基因。
   - **代谢组 / 脂质组**：先检查 `QC` 混样聚集度（PCA 质控），确认是否执行 80% 缺失过滤与 log/Pareto 标准化；差异筛选常用 `VIP >= 1` + `|log2FC| >= 1`（或 `FC >= 2 / <= 0.5`）+ `p/FDR < 0.05`。
   - **蛋白质组 / 修饰组**：画图前必须剔除 `REV__`（反库）与 `CON__`（常见污染蛋白）条目，记录缺失值处理策略。
   - **微生物组**：丰度高度稀疏，优先相对丰度堆叠图（展示 Top 10 菌属 + Others）与非参数/PERMANOVA 检验。
   - **临床生存 / 森林图**：生存分析附风险表（Risk Table）与 Log-rank P 值；森林图采用对数坐标轴（HR/OR = 1 虚线参考线）。
