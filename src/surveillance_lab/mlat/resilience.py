"""Coverage depth and single-sensor loss for an MLAT layout.

A fix needs 3 receivers (altitude known), naming a bad receiver needs 5-6 (leave-one-out), and a
layout should keep working when any one sensor fails. Depth is the number of sensors that see the
worst-covered target; losing_one repeats that with each sensor removed (the N-1 test).
"""


def depth(sites, targets, sees) -> int:
    """Fewest sensors seeing any one target."""
    return min(sum(1 for site in sites if sees(site, target)) for target in targets)


def losing_one(sites, targets, sees) -> tuple[int, object]:
    """Depth after the worst single sensor loss, and which sensor that is."""
    return min(
        ((depth([s for s in sites if s != lost], targets, sees), lost) for lost in sites),
        key=lambda pair: pair[0],
    )


def place_for_depth(candidates, targets, count: int, sees, depth_goal: int, tie_break=None) -> list:
    """Grow a layout one site at a time, each time taking the site that brings the most targets
    closer to `depth_goal` sensors. `tie_break(sites)` (lower is better) decides between equal sites."""
    chosen = []
    sensors_seeing = {target: 0 for target in targets}
    while len(chosen) < count:
        def gain(site):
            return sum(1 for target in targets if sensors_seeing[target] < depth_goal and sees(site, target))

        remaining = [candidate for candidate in candidates if candidate not in chosen]
        best_gain = max(gain(site) for site in remaining)
        tied = [site for site in remaining if gain(site) == best_gain]
        best = min(tied, key=lambda site: tie_break(chosen + [site])) if tie_break else tied[0]
        chosen.append(best)
        for target in targets:
            sensors_seeing[target] += sees(best, target)
    return chosen
