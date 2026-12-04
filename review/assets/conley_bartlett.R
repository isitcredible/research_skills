# Conley spatial-HAC variance of ONE focal coefficient with a Bartlett kernel,
# computed exactly by Frisch-Waugh-Lovell and never eigen-repaired.
#
# Why not fixest::vcov_conley: fixest's Conley kernel is uniform (truncated), which
# is not positive semi-definite, and its default vcov_fix = TRUE clips negative
# eigenvalues of the whole matrix, which rewrites the focal variance. An audit found
# a focal coefficient whose uniform-kernel variance was negative and whose reported
# SE existed only because of the repair. If fixest's uniform kernel is reported for
# comparison, tag the call `conley-uniform-robustness`, pass vcov_fix = FALSE to vcov(),
# summary() or vcov_conley() (feols() ignores it), and report the negative eigenvalues.
#
# The Bartlett (triangular) weight 1 - d/cutoff is not guaranteed positive
# semi-definite in two dimensions either, so this function reports a non-positive
# variance (se = NA, nonpositive = TRUE) instead of repairing it.
#
# Inputs, all on the same estimation sample:
#   xt        the focal regressor residualised on every other regressor in the
#             fitted model (controls, fixed effects, any spatial PCs);
#   e         the fitted model's residuals;
#   lon, lat  coordinates in degrees (haversine distances in km);
#   cutoff_km one or more bandwidths in km.
# No small-sample adjustment: intervals are normal-approximation. Memory is bounded
# by processing `chunk` rows of the distance matrix at a time.
conley_bartlett_focal <- function(xt, e, lon, lat, cutoff_km, chunk = 2000L,
                                  earth_radius_km = 6371) {
  n <- length(xt)
  if (!is.numeric(xt) || !is.numeric(e) || length(e) != n ||
      length(lon) != n || length(lat) != n ||
      any(!is.finite(c(xt, e, lon, lat))))
    stop("xt, e, lon and lat must be finite numeric vectors of equal length.")
  if (any(abs(lon) > 180) || any(abs(lat) > 90))
    stop("lon/lat must be degrees; this function computes haversine distances.")
  if (length(cutoff_km) < 1L || any(!is.finite(cutoff_km)) || any(cutoff_km <= 0))
    stop("cutoff_km must be positive and finite.")
  if (sum(xt^2) <= 0) stop("The residualised focal regressor has no variation.")
  s <- xt * e
  r <- pi / 180
  la <- lat * r
  lo <- lon * r
  num <- numeric(length(cutoff_km))
  for (start in seq(1L, n, by = chunk)) {
    idx <- start:min(n, start + chunk - 1L)
    a <- sin(outer(la[idx], la, "-") / 2)^2 +
      outer(cos(la[idx]), cos(la)) * sin(outer(lo[idx], lo, "-") / 2)^2
    dist_km <- 2 * earth_radius_km * asin(pmin(sqrt(a), 1))
    for (j in seq_along(cutoff_km)) {
      w <- pmax(1 - dist_km / cutoff_km[j], 0)
      num[j] <- num[j] + sum(s[idx] * (w %*% s))
    }
  }
  variance <- num / sum(xt^2)^2
  data.frame(cutoff_km = cutoff_km, variance = variance,
             se = ifelse(variance > 0, sqrt(pmax(variance, 0)), NA_real_),
             nonpositive = variance <= 0)
}
