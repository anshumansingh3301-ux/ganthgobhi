"""Private playback accounting, all times in seconds. Never infer coverage from a seek."""

from dataclasses import dataclass, field


def union_length(spans: list[tuple[float, float]]) -> float:
    end = total = 0.0
    for a, b in sorted(spans):
        total += max(0.0, b - max(a, end))
        end = max(end, b)
    return total


@dataclass
class Coverage:
    elapsed: float = 0.0
    legacy: float = 0.0
    replay_count: int = 0
    restart_pending: bool = False
    speed: float | None = None
    spans: list[tuple[float, float]] = field(default_factory=list)
    jumps: list[tuple[float, float]] = field(default_factory=list)

    def add(self, event: dict, duration: float):
        seconds = event.get("seconds", 0)
        if event["kind"] not in ("progress", "pause", "ended", "play", "seek", "skip"):
            return
        self.elapsed += seconds
        if "rate" not in event:
            self.legacy += seconds
            return
        self.speed = event["rate"]
        if "span" in event:
            a, b = event["span"]
            if self.restart_pending and a <= 0.05 and self.spans:
                self.replay_count += 1
            self.restart_pending = False
            self.spans.append((a, min(b, duration)))
        if event["kind"] == "seek":
            origin = event["seek_from"]
            if event["position"] > origin:
                self.jumps.append((origin, min(duration, event["position"])))
            self.restart_pending = event["position"] <= 0.05 and (
                origin > 0.05 or self.restart_pending
            )
        if event["kind"] == "ended":
            self.restart_pending = True
        if event["kind"] == "skip":
            self.jumps.append((event["position"], duration))

    def result(self, duration: float) -> dict:
        unique = min(duration, union_length(self.spans))
        # An old client recorded elapsed seconds only. Do not invent coordinates or
        # add the estimate to precise observations, which might cover the same time.
        estimated = not self.spans and self.legacy > 0
        ratio = min(1.0, self.legacy / duration) if estimated else unique / duration
        return {
            "elapsed_seconds": self.elapsed,
            "content_seconds": sum(b - a for a, b in self.spans),
            "unique_seconds": unique,
            "completion_percentage": 100 * ratio,
            "estimated": estimated,
            "legacy_seconds": self.legacy,
            "playback_speed": self.speed,
            "replay_count": self.replay_count,
            "skipped_seconds": max(0.0, union_length(self.jumps + self.spans) - unique),
        }
