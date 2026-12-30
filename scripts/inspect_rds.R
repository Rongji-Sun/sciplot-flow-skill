#!/usr/bin/env Rscript
# Standalone, zero-dependency Base-R read-only inspector for .rds / .RData / .rda objects (sciplot-flow-skill v1.0.0)
# Natively inspects:
#   - .rds (single object via readRDS) and .RData / .rda (multi-object via isolated new.env() + load)
#   - Seurat v5 / v4 (DefaultAssay, Assay5 vs Assay, Layers(), unjoined-layer warning,
#     Reductions with dims, Idents() distribution, meta.data columns + low-cardinality level counts)
#   - SingleCellExperiment (dims, assayNames, reducedDimNames, colData)
#   - DESeqDataSet (dims, design, colData, resultsNames)
#   - clusterProfiler enrichResult / gseaResult (ontology, nrow, columns, top 5 terms)
#   - phyloseq (ntaxa, nsamples, rank_names, sample_variables, phy_tree)
#   - Standard data.frame / tibble / matrix / list
#
# Usage:
#   Rscript scripts/inspect_rds.R <path_to_file.rds_or_RData>

# ---- Zero-dependency Base-R JSON serializer ----
json_escape <- function(s) {
  s <- as.character(s)
  s <- gsub("\\\\", "\\\\\\\\", s)
  s <- gsub("\"", "\\\\\"", s)
  s <- gsub("\n", "\\\\n", s)
  s <- gsub("\r", "\\\\r", s)
  s <- gsub("\t", "\\\\t", s)
  s
}

to_json <- function(x) {
  if (is.null(x)) return("null")
  if (is.logical(x) && length(x) == 1L) {
    if (is.na(x)) return("null")
    return(if (x) "true" else "false")
  }
  if (is.numeric(x) && length(x) == 1L) {
    if (is.na(x) || !is.finite(x)) return("null")
    return(format(x, scientific = FALSE, trim = TRUE))
  }
  if (is.character(x) && length(x) == 1L) {
    if (is.na(x)) return("null")
    return(paste0("\"", json_escape(x), "\""))
  }
  if (is.list(x)) {
    if (length(x) == 0L) {
      return(if (!is.null(names(x))) "{}" else "[]")
    }
    nms <- names(x)
    if (!is.null(nms) && all(nzchar(nms))) {
      pairs <- vapply(seq_along(x), function(i) {
        paste0("\"", json_escape(nms[i]), "\":", to_json(x[[i]]))
      }, character(1L))
      return(paste0("{", paste(pairs, collapse = ","), "}"))
    } else {
      elems <- vapply(x, to_json, character(1L))
      return(paste0("[", paste(elems, collapse = ","), "]"))
    }
  }
  if (length(x) == 0L) return("[]")
  elems <- vapply(seq_along(x), function(i) to_json(x[i]), character(1L))
  paste0("[", paste(elems, collapse = ","), "]")
}

summarize_categorical_df <- function(df, max_cols = 40L, max_levels = 20L) {
  out <- list()
  if (!is.data.frame(df) || ncol(df) == 0L) return(out)
  cols <- head(colnames(df), max_cols)
  for (cn in cols) {
    v <- df[[cn]]
    if (is.factor(v) || is.character(v) || is.logical(v)) {
      v_chr <- as.character(v)
      v_non_na <- v_chr[!is.na(v_chr)]
      n_u <- length(unique(v_non_na))
      if (n_u >= 1L && n_u <= max_levels) {
        tb <- sort(table(v_non_na), decreasing = TRUE)
        cnt_list <- as.list(as.integer(tb))
        names(cnt_list) <- names(tb)
        out[[cn]] <- list(n_unique = n_u, counts = cnt_list)
      }
    }
  }
  out
}

inspect_seurat <- function(obj) {
  has_so <- requireNamespace("SeuratObject", quietly = TRUE)
  if (has_so) suppressPackageStartupMessages(library(SeuratObject))

  dims <- tryCatch(as.integer(dim(obj)), error = function(e) integer(0L))
  n_features <- if (length(dims) >= 1L) dims[1L] else NA_integer_
  n_cells <- if (length(dims) >= 2L) dims[2L] else NA_integer_

  default_assay <- tryCatch(
    if (has_so) as.character(SeuratObject::DefaultAssay(obj)) else as.character(obj@active.assay),
    error = function(e) NA_character_
  )

  assay_names <- tryCatch(names(obj@assays), error = function(e) character(0L))
  assays_detail <- list()
  unjoined_assays <- character(0L)
  is_seurat_v5 <- FALSE

  for (an in assay_names) {
    a_obj <- tryCatch(obj@assays[[an]], error = function(e) NULL)
    if (is.null(a_obj)) next
    a_cls <- paste(class(a_obj), collapse = ",")
    if (grepl("Assay5", a_cls, fixed = TRUE)) is_seurat_v5 <- TRUE
    a_layers <- tryCatch(
      if (has_so) as.character(SeuratObject::Layers(a_obj)) else names(slot(a_obj, "layers")),
      error = function(e) character(0L)
    )
    counts_layers <- a_layers[grepl("^counts(\\.|_|$)", a_layers)]
    data_layers <- a_layers[grepl("^data(\\.|_|$)", a_layers)]
    has_unjoined <- (length(counts_layers) > 1L) || (length(data_layers) > 1L)
    if (has_unjoined) unjoined_assays <- c(unjoined_assays, an)

    assays_detail[[an]] <- list(
      assay_class = a_cls,
      layers = as.list(a_layers),
      has_unjoined_layers = has_unjoined
    )
  }

  red_names <- tryCatch(names(obj@reductions), error = function(e) character(0L))
  reductions_detail <- list()
  for (rn in red_names) {
    r_dim <- tryCatch(as.integer(dim(obj@reductions[[rn]]@cell.embeddings)), error = function(e) integer(0L))
    reductions_detail[[rn]] <- if (length(r_dim) == 2L) paste0(r_dim[1L], "x", r_dim[2L]) else "present"
  }

  idents_summary <- list()
  idents_vec <- tryCatch(
    if (has_so) as.character(SeuratObject::Idents(obj)) else as.character(obj@active.ident),
    error = function(e) character(0L)
  )
  if (length(idents_vec) > 0L) {
    tb <- sort(table(idents_vec), decreasing = TRUE)
    top_tb <- head(tb, 25L)
    top_list <- as.list(as.integer(top_tb))
    names(top_list) <- names(top_tb)
    idents_summary <- list(n_levels = length(tb), top_levels_counts = top_list)
  }

  meta_df <- tryCatch(obj@meta.data, error = function(e) data.frame())
  meta_cols <- head(colnames(meta_df), 50L)
  cat_cols <- summarize_categorical_df(meta_df, max_cols = 40L, max_levels = 20L)

  notes <- c(
    sprintf("识别为 Seurat %s 对象 (%s 基因 × %s 细胞)，DefaultAssay=%s。",
            if (is_seurat_v5) "v5 (Assay5)" else "v4/兼容版",
            as.character(n_features), as.character(n_cells), as.character(default_assay))
  )
  if (length(unjoined_assays) > 0L) {
    notes <- c(notes, sprintf(
      "检测到未合并的多层 Assay5 (%s)：提取表达矩阵或做 FindMarkers/DotPlot 前，请先在提取脚本中运行 JoinLayers(obj[['%s']]) 或显式指定 layer！",
      paste(unjoined_assays, collapse = ", "), unjoined_assays[1L]
    ))
  }
  if (!is.na(n_cells) && n_cells >= 5000L) {
    notes <- c(notes, "细胞数 >= 5,000：UMAP/t-SNE/FeaturePlot 导出 PDF 必须开启 ggrastr::geom_point_rast(dpi=300) 或 Python rasterized=True。")
  }

  list(
    rds_archetype = if (is_seurat_v5) "seurat_v5" else "seurat",
    seurat_version_hint = if (is_seurat_v5) "v5" else "v4_or_earlier",
    n_features_genes = n_features,
    n_cells = n_cells,
    default_assay = default_assay,
    assays = assays_detail,
    has_unjoined_layers = length(unjoined_assays) > 0L,
    unjoined_assays = as.list(unjoined_assays),
    reductions = reductions_detail,
    active_idents = idents_summary,
    meta_data_columns_total = ncol(meta_df),
    meta_data_columns_preview = as.list(meta_cols),
    meta_data_categorical_levels = cat_cols,
    recommended_plot_types = as.list(c("embedding_plot", "box_violin_distribution", "heatmap_matrix", "bar_chart")),
    require_hybrid_rasterization = isTRUE(!is.na(n_cells) && n_cells >= 5000L),
    notes = as.list(notes)
  )
}

inspect_sce <- function(obj) {
  dims <- tryCatch(as.integer(dim(obj)), error = function(e) integer(0L))
  n_features <- if (length(dims) >= 1L) dims[1L] else NA_integer_
  n_cells <- if (length(dims) >= 2L) dims[2L] else NA_integer_
  assays <- tryCatch(as.character(SummarizedExperiment::assayNames(obj)), error = function(e) character(0L))
  reds <- tryCatch(as.character(SingleCellExperiment::reducedDimNames(obj)), error = function(e) character(0L))
  cd <- tryCatch(as.data.frame(SummarizedExperiment::colData(obj)), error = function(e) data.frame())
  list(
    rds_archetype = "single_cell_experiment",
    n_features_genes = n_features,
    n_cells = n_cells,
    assays = as.list(assays),
    reductions = as.list(reds),
    col_data_columns = as.list(head(colnames(cd), 40L)),
    col_data_categorical_levels = summarize_categorical_df(cd, max_cols = 30L, max_levels = 20L),
    recommended_plot_types = as.list(c("embedding_plot", "box_violin_distribution", "heatmap_matrix", "bar_chart")),
    require_hybrid_rasterization = isTRUE(!is.na(n_cells) && n_cells >= 5000L),
    notes = as.list(c(
      sprintf("识别为 SingleCellExperiment 对象 (%s 基因 × %s 细胞)，建议先用 scripts/00_extract_plot_data.R 导出轻量 CSV 再作图。",
              as.character(n_features), as.character(n_cells))
    ))
  )
}

inspect_deseq <- function(obj) {
  dims <- tryCatch(as.integer(dim(obj)), error = function(e) integer(0L))
  design_str <- tryCatch(paste(deparse(DESeq2::design(obj)), collapse = " "), error = function(e) NA_character_)
  res_names <- tryCatch(as.character(DESeq2::resultsNames(obj)), error = function(e) character(0L))
  cd <- tryCatch(as.data.frame(SummarizedExperiment::colData(obj)), error = function(e) data.frame())
  list(
    rds_archetype = "deseq2_dataset",
    n_genes = if (length(dims) >= 1L) dims[1L] else NA_integer_,
    n_samples = if (length(dims) >= 2L) dims[2L] else NA_integer_,
    design = design_str,
    results_names = as.list(res_names),
    sample_metadata_columns = as.list(head(colnames(cd), 30L)),
    sample_metadata_levels = summarize_categorical_df(cd, max_cols = 20L, max_levels = 20L),
    recommended_plot_types = as.list(c("scatter_plot", "heatmap_matrix", "embedding_plot")),
    require_hybrid_rasterization = TRUE,
    notes = as.list(c(
      "识别为 DESeqDataSet 对象，建议先通过 scripts/00_extract_plot_data.R 导出指定对比组的差异结果表 (DEG CSV) 与 vst/rlog 标准化表达子矩阵到 02_plot_data/。"
    ))
  )
}

inspect_enrich <- function(obj) {
  res_df <- tryCatch(as.data.frame(obj@result), error = function(e) data.frame())
  ont <- tryCatch(as.character(obj@ontology), error = function(e) NA_character_)
  top_desc <- if ("Description" %in% colnames(res_df)) head(as.character(res_df$Description), 8L) else character(0L)
  list(
    rds_archetype = if (inherits(obj, "gseaResult")) "clusterprofiler_gsea" else "clusterprofiler_enrich",
    ontology = ont,
    n_terms = nrow(res_df),
    columns = as.list(colnames(res_df)),
    top_terms_preview = as.list(top_desc),
    recommended_plot_types = as.list(if (inherits(obj, "gseaResult")) c("line_chart", "bar_chart", "scatter_plot") else c("scatter_plot", "bar_chart")),
    require_hybrid_rasterization = FALSE,
    notes = as.list(c(
      sprintf("识别为 clusterProfiler 富集结果对象（共 %d 条通路），可直接导出 @result 到 02_plot_data/ 绘制气泡图、条形图或 GSEA 富集曲线。", nrow(res_df))
    ))
  )
}

inspect_phyloseq <- function(obj) {
  n_taxa <- tryCatch(as.integer(phyloseq::ntaxa(obj)), error = function(e) NA_integer_)
  n_samples <- tryCatch(as.integer(phyloseq::nsamples(obj)), error = function(e) NA_integer_)
  ranks <- tryCatch(as.character(phyloseq::rank_names(obj)), error = function(e) character(0L))
  svars <- tryCatch(as.character(phyloseq::sample_variables(obj)), error = function(e) character(0L))
  has_tree <- tryCatch(!is.null(phyloseq::phy_tree(obj, errorIfNULL = FALSE)), error = function(e) FALSE)
  list(
    rds_archetype = "phyloseq_microbiome",
    n_taxa = n_taxa,
    n_samples = n_samples,
    taxonomy_ranks = as.list(ranks),
    sample_variables = as.list(svars),
    has_phylogenetic_tree = has_tree,
    recommended_plot_types = as.list(c("bar_chart", "box_violin_distribution", "embedding_plot", "heatmap_matrix")),
    require_hybrid_rasterization = FALSE,
    notes = as.list(c(
      sprintf("识别为 phyloseq 微生物组对象 (%s taxa × %s samples)，建议按门/属水平聚合相对丰度、计算 Alpha/Beta 多样性后导出轻量表至 02_plot_data/。",
              as.character(n_taxa), as.character(n_samples))
    ))
  )
}

inspect_single_object <- function(obj) {
  cls_str <- paste(class(obj), collapse = ",")
  detail <- if (inherits(obj, "Seurat")) {
    inspect_seurat(obj)
  } else if (inherits(obj, "SingleCellExperiment")) {
    inspect_sce(obj)
  } else if (inherits(obj, "DESeqDataSet")) {
    inspect_deseq(obj)
  } else if (inherits(obj, "enrichResult") || inherits(obj, "gseaResult")) {
    inspect_enrich(obj)
  } else if (inherits(obj, "phyloseq")) {
    inspect_phyloseq(obj)
  } else if (is.data.frame(obj)) {
    list(
      rds_archetype = "r_data_frame",
      shape = as.list(as.integer(dim(obj))),
      columns_total = ncol(obj),
      columns_preview = as.list(head(colnames(obj), 40L)),
      categorical_levels = summarize_categorical_df(obj, max_cols = 25L, max_levels = 20L),
      recommended_plot_types = as.list(c("box_violin_distribution", "scatter_plot", "heatmap_matrix")),
      require_hybrid_rasterization = isTRUE(nrow(obj) >= 5000L),
      notes = as.list(c(sprintf("识别为 R data.frame (%d 行 × %d 列)，建议导出 CSV 至 02_plot_data/ 方便跨语言复用。", nrow(obj), ncol(obj))))
    )
  } else if (is.matrix(obj) || inherits(obj, "Matrix")) {
    d <- as.integer(dim(obj))
    list(
      rds_archetype = "r_matrix",
      shape = as.list(d),
      rownames_preview = as.list(head(rownames(obj), 10L)),
      colnames_preview = as.list(head(colnames(obj), 20L)),
      recommended_plot_types = as.list(c("heatmap_matrix", "embedding_plot")),
      require_hybrid_rasterization = isTRUE(length(d) >= 1L && d[1L] >= 5000L),
      notes = as.list(c(sprintf("识别为 R 矩阵对象 (%s)，建议筛选 Top-N 特征后导出子矩阵作图。", paste(d, collapse = "x"))))
    )
  } else if (is.list(obj)) {
    elem_nms <- names(obj)
    elem_cls <- vapply(head(obj, 20L), function(el) paste(class(el), collapse = "/"), character(1L))
    list(
      rds_archetype = "r_list",
      length = length(obj),
      element_names_preview = as.list(if (!is.null(elem_nms)) head(elem_nms, 20L) else character(0L)),
      element_classes_preview = as.list(unname(elem_cls)),
      recommended_plot_types = as.list(c("box_violin_distribution", "scatter_plot", "heatmap_matrix")),
      require_hybrid_rasterization = FALSE,
      notes = as.list(c(sprintf("识别为 R list 对象（共 %d 个元素），请在提取脚本中指定目标子元素。", length(obj))))
    )
  } else {
    d <- tryCatch(as.integer(dim(obj)), error = function(e) integer(0L))
    list(
      rds_archetype = "r_generic_object",
      dimensions = if (length(d) > 0L) paste(d, collapse = "x") else as.character(length(obj)),
      slots = as.list(tryCatch(slotNames(obj), error = function(e) character(0L))),
      recommended_plot_types = as.list(c("box_violin_distribution", "scatter_plot")),
      require_hybrid_rasterization = FALSE,
      notes = as.list(c(sprintf("识别为通用 R 对象 (class=%s)，建议先在 R 中提取目标表格为 CSV 后作图。", cls_str)))
    )
  }
  c(list(r_class = cls_str), detail)
}

main <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) < 1L) {
    cat(to_json(list(ok = FALSE, error = "Usage: Rscript inspect_rds.R <file.rds|file.RData|file.rda>")), "\n")
    quit(status = 1L)
  }
  file_path <- args[1L]
  if (!file.exists(file_path)) {
    cat(to_json(list(ok = FALSE, error = paste0("File not found: ", file_path))), "\n")
    quit(status = 1L)
  }

  is_rdata <- grepl("\\.(rdata|rda)$", file_path, ignore.case = TRUE)

  result <- tryCatch({
    if (is_rdata) {
      e <- new.env(parent = emptyenv())
      obj_names <- load(file_path, envir = e)
      objects_summary <- list()
      primary_name <- NULL
      priority_classes <- c("Seurat", "SingleCellExperiment", "DESeqDataSet", "phyloseq", "enrichResult", "gseaResult")

      for (nm in head(obj_names, 15L)) {
        cur_obj <- get(nm, envir = e)
        objects_summary[[nm]] <- inspect_single_object(cur_obj)
        if (is.null(primary_name) && any(vapply(priority_classes, function(cl) inherits(cur_obj, cl), logical(1L)))) {
          primary_name <- nm
        }
      }
      if (is.null(primary_name) && length(obj_names) > 0L) {
        primary_name <- obj_names[1L]
      }

      primary_detail <- if (!is.null(primary_name)) objects_summary[[primary_name]] else list()
      top_notes <- c(
        sprintf("识别为 RData/RDA 存档，共包含 %d 个对象 (%s)；加载时请使用独立环境或 load('%s') 并引用主对象名 `%s`。",
                length(obj_names), paste(head(obj_names, 10L), collapse = ", "), basename(file_path),
                if (!is.null(primary_name)) primary_name else "")
      )
      if (!is.null(primary_detail$notes)) {
        top_notes <- c(top_notes, unlist(primary_detail$notes))
      }

      list(
        ok = TRUE,
        file_format = "rdata",
        r_version = R.version.string,
        object_count = length(obj_names),
        object_names = as.list(obj_names),
        primary_object_name = primary_name,
        r_class = if (!is.null(primary_detail$r_class)) primary_detail$r_class else "RData",
        rds_archetype = if (!is.null(primary_detail$rds_archetype)) paste0("rdata_", primary_detail$rds_archetype) else "rdata_archive",
        has_unjoined_layers = isTRUE(primary_detail$has_unjoined_layers),
        recommended_plot_types = if (!is.null(primary_detail$recommended_plot_types)) primary_detail$recommended_plot_types else as.list(c("embedding_plot", "box_violin_distribution", "heatmap_matrix")),
        require_hybrid_rasterization = isTRUE(primary_detail$require_hybrid_rasterization),
        objects = objects_summary,
        notes = as.list(top_notes)
      )
    } else {
      obj <- readRDS(file_path)
      detail <- inspect_single_object(obj)
      c(list(ok = TRUE, file_format = "rds", r_version = R.version.string), detail)
    }
  }, error = function(e) {
    list(ok = FALSE, file_format = if (is_rdata) "rdata" else "rds", r_version = R.version.string, error = conditionMessage(e))
  })

  cat(to_json(result), "\n")
}

main()
