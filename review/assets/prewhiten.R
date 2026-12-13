# Basis selection inspired by Section 5 of Conley, Timothy G., Morgan Kelly,
# and Damian Kozbur (2026), "Improved Spatial Dependence-Robust Inference via
# Pre-whitening", UCD Centre for Economic Research Working Paper WP26/11.
# This helper does not compute HAC inference;
# for the focal coefficient's Conley SE use conley_bartlett.R beside it.
# Uses quantile-knotted linear B-splines and selects among the first 1..K PCs
# by absolute nearest-neighbour residual correlation. Rank and residual-df caps
# are implementation safeguards, not an assertion of exact author-code parity.
#
# The selection design must be the estimated model's full design: pass every
# regressor in `x` and the fixed effects in `fe` (a vector or data frame of
# group identifiers, expanded to dummies here). Partialling fixed effects out of
# y and x but not out of the PCs is not equivalent, and leaving them out can move
# the selected k a long way.
#
# Coordinates must be projected planar coordinates in a common distance unit
# (e.g. km in an equal-area projection), never longitude/latitude degrees; the
# helper warns when they look like degrees.
#
# The rule often has no interior minimum on smooth outcomes: the NN correlation
# keeps falling to the end of the search. `at_boundary` flags a selected k within
# `boundary_tol` of the last candidate. Such a k is set by the basis size, not
# chosen by the data: report a fixed-k path (`candidates` holds every searched
# PC) and estimates over several n_splines instead of presenting it as selected.
#
# Returned raw-spline support widths use the actual knots. PCA mixes these
# local functions: raw support widths are NOT a valid automatic HAC cutoff.
# Check the support of the basis actually used against Condition 6; see the
# spatial implementation record and software examples.
spatial_prewhiten <- function(y, x, coords, n_splines = 10, max_pcs = NULL, fe = NULL) {
  integer_scalar <- function(z) {
    is.numeric(z) && length(z) == 1L && is.finite(z) && z == floor(z)
  }
  coords <- as.matrix(coords)
  x <- as.matrix(x)
  if (!is.numeric(y) || !is.null(dim(y)) || any(!is.finite(y)))
    stop("y must be a finite numeric vector.")
  n <- length(y)
  if (n < 4L || !is.numeric(coords) || nrow(coords) != n ||
      ncol(coords) != 2L || any(!is.finite(coords)))
    stop("coords must be a finite numeric n x 2 matrix, with n >= 4.")
  if (any(apply(coords, 2L, function(z) diff(range(z))) <= 0))
    stop("Both coordinate axes must vary; use an appropriate lower-dimensional method otherwise.")
  looks_like_degrees <- all(abs(coords) <= 180) &&
    (all(abs(coords[, 2L]) <= 90) || all(abs(coords[, 1L]) <= 90))
  if (looks_like_degrees)
    warning("coords lie within longitude/latitude ranges. The helper needs projected planar ",
            "coordinates; degrees distort the splines and the nearest neighbours. If these ",
            "are already projected (a small domain in km), record why and ignore this warning.",
            call. = FALSE)
  if (!is.numeric(x) || nrow(x) != n || any(!is.finite(x)))
    stop("x must be a finite numeric vector/matrix with n rows.")
  fe_matrix <- NULL
  if (!is.null(fe)) {
    fe <- as.data.frame(fe)
    if (nrow(fe) != n || anyNA(fe))
      stop("fe must have n rows and no missing values.")
    fe[] <- lapply(fe, factor)
    if (any(vapply(fe, nlevels, integer(1L)) < 2L))
      stop("Every fixed-effect variable in fe must have at least two levels.")
    fe_matrix <- model.matrix(~ ., data = fe)[, -1L, drop = FALSE]
  }
  if (!integer_scalar(n_splines) || n_splines < 2L)
    stop("n_splines must be an integer >= 2.")
  if (!is.null(max_pcs) && (!integer_scalar(max_pcs) || max_pcs < 1L))
    stop("max_pcs must be a positive integer or NULL.")
  bx <- splines::bs(coords[, 1L], df = n_splines, degree = 1L, intercept = TRUE)
  by <- splines::bs(coords[, 2L], df = n_splines, degree = 1L, intercept = TRUE)
  tensor <- do.call(cbind, lapply(seq_len(ncol(bx)), function(i) bx[, i] * by))
  pca <- prcomp(tensor, center = TRUE, scale. = FALSE)
  # Numerical rank of the realized, centered tensor, not its theoretical ceiling.
  tol <- max(dim(tensor)) * .Machine$double.eps
  basis_rank <- sum(pca$sdev > max(pca$sdev) * tol)
  base <- cbind(Intercept = 1, x, fe_matrix)
  base_rank <- qr(base)$rank
  search_ceiling <- min(basis_rank, floor(n / 2), n - base_rank - 2L)
  if (search_ceiling < 1L) stop("Insufficient basis rank or residual degrees of freedom for a PC search.")
  if (is.null(max_pcs)) max_pcs <- search_ceiling
  if (max_pcs > search_ceiling)
    stop(sprintf("max_pcs exceeds the rank/residual-df search ceiling (%d).", search_ceiling))
  pcs <- pca$x[, seq_len(max_pcs), drop = FALSE]
  colnames(pcs) <- paste0("PC", seq_len(max_pcs))
  distances <- as.matrix(dist(coords))
  diag(distances) <- Inf
  # Repeated locations allowed: first row in a distance tie is selected.
  nn <- apply(distances, 1L, which.min)
  rm(distances)
  nn_corrs <- rep(NA_real_, max_pcs)
  fitted_ranks <- integer(max_pcs)
  baseline_residual <- lm.fit(base, y)$residuals
  if (sum(baseline_residual^2) <= .Machine$double.eps * sum((y - mean(y))^2) ||
      sum((y - mean(y))^2) == 0)
    stop("Baseline outcome residual variance is numerically zero.")
  for (k in seq_len(max_pcs)) {
    fit <- lm.fit(cbind(base, pcs[, seq_len(k), drop = FALSE]), y)
    fitted_ranks[k] <- fit$rank
    res <- fit$residuals
    # Skip aliased PCs and degenerate residuals; do not select a numerical fit.
    if (fit$rank != base_rank + k || n - fit$rank < 2L ||
        sum(res^2) <= .Machine$double.eps * sum(baseline_residual^2) ||
        sd(res[nn]) == 0) next
    nn_corrs[k] <- abs(cor(res, res[nn]))
  }
  if (!any(is.finite(nn_corrs))) stop("No nondegenerate candidate PC model; inspect rank and residual variation.")
  score <- replace(nn_corrs, !is.finite(nn_corrs), Inf)
  optimal_k <- which.min(score)
  last_candidate <- max(which(is.finite(nn_corrs)))
  boundary_tol <- max(2L, as.integer(ceiling(0.05 * last_candidate)))
  at_boundary <- (optimal_k == last_candidate) ||
    (last_candidate > boundary_tol && optimal_k > last_candidate - boundary_tol)
  if (at_boundary)
    warning(sprintf(paste0(
      "Selected k = %d is at the end of the search (last candidate %d): the nearest-neighbour ",
      "rule found no interior minimum, so the basis size sets k. Report a fixed-k path and ",
      "estimates over several n_splines; do not present this k as chosen by the data."),
      optimal_k, last_candidate), call. = FALSE)
  selected <- pcs[, seq_len(optimal_k), drop = FALSE]
  support <- function(b) {
    boundary <- attr(b, "Boundary.knots")
    knots <- c(rep(boundary[1L], 2L), attr(b, "knots"), rep(boundary[2L], 2L))
    list(knots = knots, widths = knots[seq_len(ncol(b)) + 2L] - knots[seq_len(ncol(b))])
  }
  sx <- support(bx); sy <- support(by)
  baseline_nn_corr <- if (sd(baseline_residual[nn]) > 0) abs(cor(baseline_residual, baseline_residual[nn])) else NA_real_
  list(optimal_k = optimal_k, at_boundary = at_boundary, last_candidate = last_candidate,
       boundary_tol = boundary_tol, baseline_nn_corr = baseline_nn_corr, nn_corrs = nn_corrs,
       PCs = selected, candidates = pcs,
       basis_rank = basis_rank, search_ceiling = search_ceiling, baseline_rank = base_rank,
       fe_columns = if (is.null(fe_matrix)) 0L else ncol(fe_matrix),
       fitted_ranks = fitted_ranks, residual_df = n - fitted_ranks[optimal_k],
       knots = list(x = sx$knots, y = sy$knots),
       raw_support_widths = list(x = sx$widths, y = sy$widths),
       raw_tensor_support_diameter_bound = sqrt(max(sx$widths)^2 + max(sy$widths)^2),
       domain_diameter_bound = sqrt(sum(apply(coords, 2L, function(z) diff(range(z)))^2)),
       coordinates_look_like_degrees = looks_like_degrees,
       coordinate_metric = "projected Euclidean; units supplied by caller")
}
