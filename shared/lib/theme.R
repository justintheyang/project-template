# R counterpart to lib/theme.py. Reads shared/style.toml and exposes
# `apply_theme()` (a ggplot theme function) and `palette` (named list).
#
# Usage in an analysis chunk:
#
#     source(here::here("shared/lib/theme.R"))
#     ggplot(df, aes(x, y, colour = condition)) +
#       geom_line() +
#       scale_colour_manual(values = unlist(palette)) +
#       apply_theme()

suppressPackageStartupMessages({
  library(RcppTOML)
  library(ggplot2)
  library(here)
})

.style <- RcppTOML::parseTOML(here::here("shared/style.toml"))

palette <- .style$colors

apply_theme <- function() {
  ggplot2::theme_minimal(
    base_family = .style$fonts$family,
    base_size   = .style$fonts$size_body
  ) +
    ggplot2::theme(
      plot.title   = ggplot2::element_text(size = .style$fonts$size_title),
      plot.background = ggplot2::element_rect(fill = "white", colour = NA),
      panel.background = ggplot2::element_rect(fill = "white", colour = NA)
    )
}
