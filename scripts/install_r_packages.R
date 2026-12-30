#!/usr/bin/env Rscript
# One-click R plotting & multi-omics visualization package installer for sciplot-flow-skill v1.0.0
# Usage:
#   Rscript scripts/install_r_packages.R
#   Rscript scripts/install_r_packages.R --mirror https://mirrors.tuna.tsinghua.edu.cn/CRAN/
#   Rscript scripts/install_r_packages.R --bioc   # Also install ComplexHeatmap via Bioconductor

args <- commandArgs(trailingOnly = TRUE)
cran_repo <- "https://cloud.r-project.org"
install_bioc <- FALSE

i <- 1L
while (i <= length(args)) {
  if (args[i] == "--mirror" && i < length(args)) {
    cran_repo <- args[i + 1L]
    i <- i + 2L
  } else if (args[i] == "--bioc") {
    install_bioc <- TRUE
    i <- i + 1L
  } else {
    i <- i + 1L
  }
}

options(repos = c(CRAN = cran_repo))
cat("================================================================\n")
cat("  sciplot-flow-skill v1.0.0 R 科研绘图依赖一键安装程序\n")
cat("  CRAN 源:", cran_repo, "\n")
cat("================================================================\n")

user_lib <- Sys.getenv("R_LIBS_USER")
if (nzchar(user_lib)) {
  user_lib <- path.expand(user_lib)
  if (!dir.exists(user_lib)) {
    dir.create(user_lib, recursive = TRUE, showWarnings = FALSE)
  }
  .libPaths(c(user_lib, .libPaths()))
}

core_pkgs <- c(
  "tidyverse", "readxl", "ggplot2", "ggpubr", "ggsci",
  "patchwork", "pheatmap", "rstatix", "svglite",
  "ggrepel", "scales", "RColorBrewer", "viridis", "ggrastr"
)

installed <- rownames(installed.packages())
missing_pkgs <- setdiff(core_pkgs, installed)

if (length(missing_pkgs) == 0L) {
  cat("[OK] 全部 14 个核心 R 绘图包均已安装，无需重复安装。\n")
} else {
  cat("[安装] 待安装的 CRAN 包 (", length(missing_pkgs), "个):\n  ",
      paste(missing_pkgs, collapse = ", "), "\n", sep = "")
  ncpus <- suppressWarnings(max(1L, parallel::detectCores(logical = FALSE) - 1L, na.rm = TRUE))
  if (is.na(ncpus) || ncpus < 1L) ncpus <- 1L
  install.packages(missing_pkgs, dependencies = TRUE, Ncpus = ncpus)
}

if (install_bioc) {
  cat("\n[Bioconductor] 正在检查并安装 ComplexHeatmap（高密度组学热图推荐）...\n")
  if (!requireNamespace("BiocManager", quietly = TRUE)) {
    install.packages("BiocManager")
  }
  if (!requireNamespace("ComplexHeatmap", quietly = TRUE)) {
    BiocManager::install("ComplexHeatmap", update = FALSE, ask = FALSE)
  }
}

cat("\n>>> 最终安装状态校验:\n")
status <- sapply(core_pkgs, requireNamespace, quietly = TRUE)
for (pkg in names(status)) {
  tag <- if (isTRUE(status[[pkg]])) "[OK]  " else "[FAIL]"
  cat(sprintf("  %s %s\n", tag, pkg))
}

failed <- names(status)[!status]
if (length(failed) > 0L) {
  cat("\n[提示] 部分包安装失败:", paste(failed, collapse = ", "), "\n")
  if (Sys.info()[["sysname"]] == "Linux") {
    cat("  Linux (Ubuntu/Debian) 常见缺库修复命令:\n")
    cat("  sudo apt update && sudo apt install -y build-essential gfortran cmake pkg-config \\\n")
    cat("    libuv1-dev libcurl4-openssl-dev libssl-dev libxml2-dev libgit2-dev \\\n")
    cat("    libfontconfig1-dev libharfbuzz-dev libfribidi-dev \\\n")
    cat("    libfreetype6-dev libpng-dev libtiff-dev libjpeg-dev libcairo2-dev\n")
  }
  quit(status = 1L)
}
cat("\n[完成] R 绘图环境全部核心包就绪！\n")
