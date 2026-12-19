from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass


@dataclass
class Anomaly:
    group_key: tuple[str, str]
    strength: float
    reason: str


class StatisticalAnomalyDetector:
    """Detect bursts using fixed-width bins and a median/MAD baseline."""

    def __init__(
        self,
        threshold: float = 1.5,
        bin_seconds: int = 30,
        minimum_bins: int = 4,
        minimum_group_events: int = 3,
        maximum_bins: int = 10_000,
    ) -> None:
        if (
            threshold <= 0 or bin_seconds <= 0 or minimum_bins < 4
            or minimum_group_events < 2 or maximum_bins < minimum_bins
        ):
            raise ValueError("Detector thresholds must be positive and require at least four bins.")
        self.threshold = threshold
        self.bin_seconds = bin_seconds
        self.minimum_bins = minimum_bins
        self.minimum_group_events = minimum_group_events
        self.maximum_bins = maximum_bins

    def detect(self, events: list, groups: list[dict]) -> list[Anomaly]:
        relevant = [
            event for event in events
            if event.severity in {"WARNING", "ERROR", "CRITICAL"}
        ]
        if len(relevant) < self.minimum_group_events:
            return []

        start = min(event.timestamp for event in events)
        end = max(event.timestamp for event in events)
        span_seconds = max(0, int((end - start).total_seconds()))
        effective_bin_seconds = max(
            self.bin_seconds,
            (span_seconds + self.maximum_bins - 2) // (self.maximum_bins - 1),
        )
        bin_count = span_seconds // effective_bin_seconds + 1
        if bin_count < self.minimum_bins:
            return []

        group_counts: dict[tuple[str, str], Counter[int]] = defaultdict(Counter)
        for event in relevant:
            key = (event.service_name, event.event_template or event.message)
            index = int((event.timestamp - start).total_seconds() // effective_bin_seconds)
            group_counts[key][min(index, bin_count - 1)] += 1

        anomalies = []
        for group in groups:
            if group["severity"] not in {"WARNING", "ERROR", "CRITICAL"}:
                continue
            key = (group["service_name"], group["event_template"])
            counts_by_bin = group_counts.get(key, Counter())
            group_event_count = sum(counts_by_bin.values())
            if group_event_count < self.minimum_group_events:
                continue

            _, peak = max(counts_by_bin.items(), key=lambda item: item[1])
            baseline_frequencies = Counter(counts_by_bin.values())
            baseline_frequencies[0] += bin_count - len(counts_by_bin)
            baseline_frequencies[peak] -= 1
            if not baseline_frequencies[peak]:
                del baseline_frequencies[peak]
            baseline_median = _median_from_frequencies(baseline_frequencies)
            deviation_frequencies: Counter[int] = Counter()
            for value, frequency in baseline_frequencies.items():
                deviation_frequencies[abs(value - baseline_median)] += frequency
            mad = _median_from_frequencies(deviation_frequencies)
            robust_deviation = 1.4826 * mad
            required_excess = max(2.0, self.threshold * robust_deviation)
            excess = peak - baseline_median
            if peak < 3 or excess <= required_excess:
                continue

            strength = min(1.0, excess / max(peak, 1))
            anomalies.append(Anomaly(
                group_key=key,
                strength=round(strength, 3),
                reason=(
                    f"{peak} matching events in one {effective_bin_seconds}s bin exceeded "
                    f"the baseline median {baseline_median:g} by {excess:g} "
                    f"(MAD {mad:g}; minimum {required_excess:g})"
                ),
            ))
        return sorted(anomalies, key=lambda item: item.strength, reverse=True)


def _median_from_frequencies(frequencies: Counter[int]) -> float:
    total = sum(frequencies.values())
    if not total:
        return 0.0
    ordered = sorted(frequencies.items())

    def at(index: int) -> int:
        position = 0
        for value, count in ordered:
            position += count
            if index < position:
                return value
        raise IndexError("Frequency histogram is inconsistent.")

    middle = total // 2
    if total % 2:
        return float(at(middle))
    return (at(middle - 1) + at(middle)) / 2
