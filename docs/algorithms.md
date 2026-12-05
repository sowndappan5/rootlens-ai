# Algorithms

## Template extraction

UUID, IP/port, hexadecimal, and numeric values are replaced with stable placeholders. Complexity is approximately O(n*m) for a document with n events and m regular expressions.

Assumptions: variable identifiers can be masked locally. Failure modes include over-grouping dynamic text and losing useful variables.

## Duplicate aggregation

Events are keyed by service and template, preserving original event IDs. Complexity is O(n) after parsing.

## Frequency anomaly detection

The incident window is split at its midpoint. A group is anomalous when it has at least two post-midpoint errors and the post/pre ratio is at least 1.5. Strength is capped at 1.0.

Failure modes include short windows, high baseline variability, and gradual failures.

## Temporal precedence

The earliest group in a 300-second configurable window receives 1.0 precedence. Later groups decay to zero. This is ordering information, not causation.

## Dependency proximity

A candidate is 1.0 if it is affected or reached within two graph hops of an affected service; otherwise it is 0.0. Cycles are handled by NetworkX shortest paths, and disconnected nodes produce no proximity evidence.

## Root cause ranking

The weighted formula is transparent and configurable. It is suitable for explainability and contributor extension but is not statistically calibrated.
