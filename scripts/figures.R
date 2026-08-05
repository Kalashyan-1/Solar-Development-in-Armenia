local({
  prefix <- dirname(dirname(R.home()))
  proj_dir <- file.path(prefix, "share", "proj")
  gdal_dir <- file.path(prefix, "share", "gdal")
  if (dir.exists(proj_dir)) Sys.setenv(PROJ_LIB = proj_dir, PROJ_DATA = proj_dir)
  if (dir.exists(gdal_dir)) Sys.setenv(GDAL_DATA = gdal_dir)
  Sys.setenv(PROJ_NETWORK = "OFF")
})

suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(readr)
  library(scales)
  library(forcats)
  library(stringr)
  library(ggrepel)
  library(viridis)
  library(patchwork)
  library(sf)
  library(rnaturalearth)
})

args <- commandArgs(trailingOnly = TRUE)
root <- if (length(args) >= 1) args[1] else getwd()
data_dir <- file.path(root, "data")
fig_dir <- file.path(root, "paper", "figures")
png_dir <- file.path(fig_dir, "png")
dir.create(fig_dir, showWarnings = FALSE, recursive = TRUE)
dir.create(png_dir, showWarnings = FALSE, recursive = TRUE)

# Shared style
ZONE_COLORS <- c(Premium = "#c1272d", High = "#f6921e",
                 Moderate = "#2d9bf0", Marginal = "#8c8c8c")
ZONE_ORDER <- c("Premium", "High", "Moderate", "Marginal")
MONTH_LABELS <- c("J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D")

theme_pub <- function(base_size = 11) {
  theme_bw(base_size = base_size, base_family = "serif") +
    theme(
      plot.title = element_text(face = "bold", size = base_size + 2, hjust = 0),
      plot.subtitle = element_text(size = base_size - 1, colour = "grey35"),
      axis.title = element_text(face = "bold"),
      panel.grid.minor = element_blank(),
      panel.grid.major = element_line(colour = "grey88", linewidth = 0.3),
      panel.border = element_rect(colour = "grey40", linewidth = 0.4),
      legend.background = element_rect(fill = alpha("white", 0.7), colour = NA),
      legend.key.size = unit(0.9, "lines"),
      strip.background = element_rect(fill = "grey92", colour = "grey40", linewidth = 0.3),
      strip.text = element_text(face = "bold", size = base_size - 1),
      plot.margin = margin(6, 10, 6, 6)
    )
}

clean_name <- function(x) {
  x |>
    str_replace("_SREP", "") |>
    str_replace("_CRD", "") |>
    str_replace("_city", "")
}

save_fig <- function(plot, name, width, height) {
  ggsave(file.path(fig_dir, paste0(name, ".pdf")), plot,
         width = width, height = height, units = "in", device = cairo_pdf)
  ggsave(file.path(png_dir, paste0(name, ".png")), plot,
         width = width, height = height, units = "in", dpi = 200)
  cat(name, "\n")
}

rd <- function(f) read_csv(file.path(data_dir, f), show_col_types = FALSE)

# Load tables
site    <- rd("pv_yield_by_site.csv")
suit    <- rd("suitability_ranking.csv")
zone    <- rd("solar_microzones.csv")
wts     <- rd("ahp_weights.csv")
sens    <- rd("sensitivity_analysis.csv")
mon     <- rd("pv_yield_monthly.csv")
val     <- rd("validation_comparison.csv")
cal     <- rd("calibration_factor.csv")
crit    <- rd("criteria_matrix.csv")
yr      <- rd("pv_yield_by_site_year.csv")
climmon <- rd("armenia_solar_monthly.csv")
persp   <- rd("perspective_ranking.csv")

zone_lu <- zone |> select(name, microzone) |>
  mutate(microzone = factor(microzone, levels = ZONE_ORDER))

# Country outlines for the maps
world <- ne_countries(scale = "medium", returnclass = "sf")
am_bbox <- list(xmin = 43.3, xmax = 46.8, ymin = 38.7, ymax = 41.4)
armenia <- world |> filter(admin == "Armenia")
neighbours <- world |> filter(admin %in% c("Georgia", "Azerbaijan", "Turkey", "Iran"))

base_map <- function() {
  ggplot() +
    geom_sf(data = neighbours, fill = "grey95", colour = "grey75", linewidth = 0.3) +
    geom_sf(data = armenia, fill = "#fbfbf2", colour = "grey30", linewidth = 0.6) +
    coord_sf(xlim = c(am_bbox$xmin, am_bbox$xmax),
             ylim = c(am_bbox$ymin, am_bbox$ymax), expand = FALSE) +
    labs(x = "Longitude (deg E)", y = "Latitude (deg N)")
}

# Study area map
fig_study_area <- function() {
  frame <- suit |> left_join(zone_lu, by = "name")
  top <- frame |> slice_min(rank, n = 10)
  p <- base_map() +
    geom_point(data = frame,
               aes(lon, lat, colour = microzone, size = capacity_factor_pct),
               alpha = 0.9, stroke = 0.3) +
    geom_point(data = frame, aes(lon, lat, size = capacity_factor_pct),
               shape = 21, colour = "grey20", fill = NA, stroke = 0.3) +
    geom_text_repel(data = top, aes(lon, lat, label = clean_name(name)),
                    size = 2.6, family = "serif", min.segment.length = 0,
                    box.padding = 0.3, max.overlaps = 20, seed = 1) +
    scale_colour_manual(values = ZONE_COLORS, name = "Micro zone") +
    scale_size_continuous(range = c(1.5, 6), name = "Capacity\nfactor (%)") +
    labs(title = "Study area: 59 monitored sites across Armenia",
         subtitle = "Colour shows the solar micro zone, point size shows the capacity factor") +
    theme_pub() +
    guides(colour = guide_legend(override.aes = list(size = 3.5)))
  save_fig(p, "fig_study_area1231", 7.4, 6.4)
}

# Suitability map
fig_suitability_map <- function() {
  frame <- suit
  top <- frame |> slice_min(rank, n = 10) |>
    mutate(lab = paste0(rank, ". ", clean_name(name)))
  p <- base_map() +
    geom_point(data = frame, aes(lon, lat, fill = CSSI),
               shape = 21, size = 3.6, colour = "grey20", stroke = 0.3) +
    geom_text_repel(data = top, aes(lon, lat, label = lab),
                    size = 2.6, fontface = "bold", family = "serif",
                    min.segment.length = 0, box.padding = 0.3,
                    max.overlaps = 20, seed = 2) +
    scale_fill_viridis(option = "D", name = "CSSI", direction = 1) +
    labs(title = "Composite Solar Suitability Index across Armenia",
         subtitle = "Higher index values mark the most balanced sites for solar development") +
    theme_pub()
  save_fig(p, "fig_suitability_map_TRY", 7.4, 6.4)
}

# Monthly irradiance climatology by region (small multiples)
fig_monthly_climatology <- function() {
  regional <- climmon |>
    group_by(region, month) |>
    summarise(GHI = mean(ALLSKY_SFC_SW_DWN, na.rm = TRUE), .groups = "drop")
  backdrop <- regional |> rename(region_bg = region)
  p <- ggplot(regional, aes(month, GHI)) +
    geom_line(data = backdrop, aes(month, GHI, group = region_bg),
              colour = "grey85", linewidth = 0.3) +
    geom_line(colour = "#c1272d", linewidth = 0.8) +
    geom_point(colour = "#c1272d", size = 1.1) +
    facet_wrap(~region, ncol = 4) +
    scale_x_continuous(breaks = 1:12, labels = MONTH_LABELS) +
    labs(title = "Monthly global horizontal irradiance by region",
         subtitle = "Each panel shows one region against the grey envelope of all regions",
         x = "Month", y = expression(bold("Daily GHI (kWh/m"^2*"/day)"))) +
    theme_pub(10)
  save_fig(p, "fig_monthly_climatology", 7.4, 5.4)
}

# AHP criterion weights
fig_ahp_weights <- function() {
  frame <- wts |> mutate(criterion = fct_reorder(criterion, weight))
  p <- ggplot(frame, aes(weight, criterion)) +
    geom_col(fill = "#2d6a9f", colour = "grey25", linewidth = 0.3, width = 0.7) +
    geom_text(aes(label = sprintf("%.3f", weight)), hjust = -0.15,
              size = 3, family = "serif") +
    scale_x_continuous(limits = c(0, 0.5), expand = expansion(mult = c(0, 0.02))) +
    labs(title = "Criterion weights from the analytic hierarchy process",
         subtitle = "Weights sum to one and reflect the relative importance of each factor",
         x = "AHP weight", y = NULL) +
    theme_pub()
  save_fig(p, "fig_ahp_weights", 7.0, 3.8)
}

# Correlation heatmap of siting variables
fig_corr_heatmap <- function() {
  cols <- c(specific_yield = "Net yield", capacity_factor_pct = "Cap factor",
            KT_mean = "Clearness", yield_cv_pct = "Yield CV",
            T2M_MAX_JJA = "Summer Tmax", WS10M_mean = "Wind",
            snow_covered_days = "Snow days", snow_loss_pct = "Snow loss",
            elevation_m = "Elevation", CSSI = "CSSI")
  m <- suit |> select(all_of(names(cols)))
  colnames(m) <- unname(cols)
  cm <- cor(m, use = "pairwise.complete.obs")
  long <- as.data.frame(as.table(cm)) |>
    setNames(c("x", "y", "r")) |>
    mutate(x = factor(x, levels = unname(cols)),
           y = factor(y, levels = rev(unname(cols))))
  p <- ggplot(long, aes(x, y, fill = r)) +
    geom_tile(colour = "white", linewidth = 0.6) +
    geom_text(aes(label = sprintf("%.2f", r)), size = 2.5, family = "serif") +
    scale_fill_gradient2(low = "#2166ac", mid = "white", high = "#b2182b",
                         midpoint = 0, limits = c(-1, 1), name = "Pearson r") +
    labs(title = "Correlation among siting variables", x = NULL, y = NULL) +
    theme_pub(10) +
    theme(axis.text.x = element_text(angle = 40, hjust = 1),
          panel.grid.major = element_blank()) +
    coord_fixed()
  save_fig(p, "fig_corr_heatmap", 6.8, 6.0)
}

# Sensitivity of ranks to the energy weight
fig_sensitivity <- function() {
  long <- sens |> pivot_longer(-w_C1, names_to = "site", values_to = "rank") |>
    mutate(site = clean_name(site))
  order_by <- long |> group_by(site) |> summarise(m = mean(rank), .groups = "drop") |>
    arrange(m)
  long <- long |> mutate(site = factor(site, levels = rev(order_by$site)))
  p <- ggplot(long, aes(factor(w_C1), site, fill = rank)) +
    geom_tile(colour = "white", linewidth = 0.6) +
    geom_text(aes(label = rank, colour = rank <= 5), size = 3, family = "serif") +
    scale_fill_viridis(option = "D", direction = -1, name = "Rank\n(1 = best)") +
    scale_colour_manual(values = c("TRUE" = "white", "FALSE" = "grey15"),
                        guide = "none") +
    labs(title = "Rank stability of the leading sites",
         subtitle = "Rows are the eight best sites under the balanced weighting; columns sweep the energy weight",
         x = "Weight on the energy yield criterion", y = NULL) +
    theme_pub(10) +
    theme(panel.grid.major = element_blank())
  save_fig(p, "fig_sensitivity", 7.2, 4.0)
}

# Normalised criterion profiles by micro zone (radar)
fig_microzone_profiles <- function() {
  ncols <- c("C1_yield_n", "C2_clearness_n", "C3_reliability_n",
             "C4_thermal_n", "C5_wind_n", "C6_lowsnow_n")
  labels <- c("Net yield", "Clearness", "Reliability",
              "Thermal\nadvantage", "Wind\ncooling", "Low snow\nrisk")
  profiles <- crit |> left_join(zone_lu, by = "name") |>
    filter(!is.na(microzone)) |>
    group_by(microzone) |>
    summarise(across(all_of(ncols), mean), .groups = "drop") |>
    pivot_longer(all_of(ncols), names_to = "criterion", values_to = "value") |>
    mutate(criterion = factor(criterion, levels = ncols, labels = labels),
           microzone = factor(microzone, levels = rev(ZONE_ORDER)))
  p <- ggplot(profiles, aes(criterion, microzone, fill = value)) +
    geom_tile(colour = "white", linewidth = 0.8) +
    geom_text(aes(label = sprintf("%.2f", value), colour = value > 0.5),
              size = 3, family = "serif") +
    scale_fill_viridis(option = "D", limits = c(0, 1),
                       name = "Normalised score") +
    scale_colour_manual(values = c("TRUE" = "grey15", "FALSE" = "white"),
                        guide = "none") +
    labs(title = "Criterion strength profile by micro zone",
         subtitle = "Cell is the zone mean of each criterion scaled from 0 (weakest site) to 1 (strongest site)",
         x = NULL, y = "Micro zone") +
    theme_pub(10) +
    theme(axis.text.x = element_text(face = "bold"),
          panel.grid.major = element_blank()) +
    coord_fixed()
  save_fig(p, "fig_microzone_profiles", 7.2, 3.9)
}

# Snow covered days per year for the most affected sites
fig_snow_impact <- function() {
  frame <- site |> left_join(zone_lu, by = "name") |>
    mutate(label = clean_name(name))
  top <- frame |> slice_max(snow_covered_days, n = 22) |>
    mutate(label = fct_reorder(label, snow_covered_days))
  p <- ggplot(top, aes(snow_covered_days, label, fill = microzone)) +
    geom_col(colour = "grey25", linewidth = 0.2, width = 0.75) +
    scale_fill_manual(values = ZONE_COLORS, name = "Micro zone") +
    labs(title = "Snow covered days per year for the most affected sites",
         subtitle = "Days when snow sits on the array and cannot melt off, the main driver of winter energy loss",
         x = "Snow covered days per year", y = NULL) +
    theme_pub(10) +
    theme(legend.position = c(0.85, 0.2))
  save_fig(p, "fig_snow_impact", 7.0, 5.2)
}

# Ranks across decision perspectives
# Sites shown are the eight best consensus sites plus the six with the most snow
# covered days per year. Line colour encodes the mean annual snow covered days,
# so the reader can see that snowier sites fall under the operational view.
fig_perspective_ranks <- function() {
  rank_cols <- c(rank_energy = "Energy\nfirst",
                 rank_resource = "Resource\nquality",
                 rank_balanced = "Balanced\nexpert",
                 rank_operational = "Operational\nrobustness")
  snow <- site |> select(name, snow_covered_days)
  pj <- persp |> left_join(snow, by = "name")
  best <- pj |> slice_min(consensus_rank, n = 8) |> pull(name)
  snowiest <- pj |> slice_max(snow_covered_days, n = 6) |> pull(name)
  sel <- unique(c(best, snowiest))
  long <- pj |> filter(name %in% sel) |>
    select(name, snow_covered_days, all_of(names(rank_cols))) |>
    pivot_longer(-c(name, snow_covered_days), names_to = "perspective",
                 values_to = "rank") |>
    mutate(perspective = factor(rank_cols[perspective], levels = unname(rank_cols)),
           label = clean_name(name))
  ends <- long |> filter(perspective == levels(perspective)[length(rank_cols)])
  starts <- long |> filter(perspective == levels(perspective)[1])
  p <- ggplot(long, aes(perspective, rank, group = name, colour = snow_covered_days)) +
    geom_line(linewidth = 1) +
    geom_point(size = 2.2) +
    geom_text_repel(data = ends, aes(label = label), size = 2.6, family = "serif",
                    direction = "y", hjust = 0, nudge_x = 0.25, segment.size = 0.2,
                    max.overlaps = 30, seed = 5) +
    geom_text_repel(data = starts, aes(label = label), size = 2.6, family = "serif",
                    direction = "y", hjust = 1, nudge_x = -0.25, segment.size = 0.2,
                    max.overlaps = 30, seed = 6) +
    scale_y_reverse(breaks = pretty_breaks()) +
    scale_colour_viridis(option = "B", direction = -1, end = 0.9,
                         name = "Snow days/yr") +
    expand_limits(x = c(0.2, length(rank_cols) + 0.8)) +
    labs(title = "How site ranking shifts across decision perspectives",
         subtitle = "Eight best consensus sites and six snowiest sites; darker lines have more snow days",
         x = NULL, y = "Rank (1 = best)") +
    theme_pub(10)
  save_fig(p, "fig_perspective_ranks", 7.6, 6.0)
}

# Render everything
fig_study_area()
fig_suitability_map()
fig_monthly_climatology()
fig_ahp_weights()
fig_corr_heatmap()
fig_sensitivity()
fig_microzone_profiles()
fig_snow_impact()
fig_perspective_ranks()
cat("\nAll figures written to", fig_dir, "\n")
