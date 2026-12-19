 Implemented algorithms

These are deterministic heuristics in v0.1.1, not calibrated ML outputs.

## Template masking and aggregation

UUID, IP, hexadecimal, and numeric values are masked. Events are grouped by service/template while original IDs remain attached. This is lightweight but can over-group meaningful values; an optional parser adapter is a contributor task.

## Fixed-bin median/MAD burst detector

Warning/error groups are counted in equal 30-second bins across the observed event span. Bin width expands only when needed to cap the total at 10,000 bins, avoiding allocations proportional to arbitrary timestamp spans. A sparse per-template histogram includes implicit empty bins. With at least four bins and three group observations, the largest bin is compared with the median and median absolute deviation (MAD) of the remaining bins. A peak must exceed `median + max(2, threshold * 1.4826 * MAD)` and contain at least three events. The default threshold multiplier is 1.5.

The detector abstains on short or sparse telemetry. Sparse histograms bound memory to event/bin observations rather than allocating a dense group-by-time matrix. It handles steady background counts better than a midpoint split, but bin-boundary effects, adaptive coarse bins on wide spans, nonstationarity, irregular collection, and absent healthy baselines remain limitations. The normalized strength is a ranking feature, not probability.

## Temporal precedence

Abnormal groups nearer the earliest observed abnormal group receive greater precedence within the configured window. This does not establish cause and can be affected by clock skew or detection delays.

## Dependency proximity

An edge `service -> dependency` means a caller depends on the target. For a candidate dependency, the graph score aggregates short paths from other affected callers to the candidate, excluding the candidate itself. Disconnected and reverse-only relationships add no support. This describes topology consistency, not causality.

## Cause labels

Small phrase rules recognize only specific known diagnostics. Generic mentions of databases, timeouts, connectivity, or cache do not imply a known failure class. Unmatched patterns remain explicitly unclassified and cause an inconclusive report.

## Candidate score

`0.35 * anomaly_strength + 0.25 * temporal_precedence + 0.20 * dependency_proximity + 0.10 * severity + 0.10 * frequency`

Weights are heuristic and configurable. The score is not a probability, causal confidence, or evidence that the ranking outperforms simple baselines.
