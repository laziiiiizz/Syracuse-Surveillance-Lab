"""Where to put reference transmitters so every MLAT receiver can be synchronised.

A reference transmitter at a surveyed spot sends a known signal; each receiver that hears it can
correct its own clock (the Sensis design, and "transponder synchronisation" in the NLR/Eurocontrol
WAM report). That only works for receivers with line of sight to a transmitter, so the sites are
chosen to cover every receiver, greedily: always the site that serves the most receivers still
short of transmitters.
"""


def cover_with_references(sensors, seen_from: dict, each_sees: int = 1) -> list | None:
    """Transmitter sites so that every sensor sees at least `each_sees` of them, or None.

    `seen_from` maps a candidate site to the set of sensors with line of sight to it. None means
    some sensor cannot reach enough sites at all, which no choice of sites can fix.
    """
    needed = {sensor: each_sees for sensor in sensors}
    chosen = []
    while any(needed.values()):
        def gain(site):
            return sum(1 for sensor in seen_from[site] if needed.get(sensor, 0) > 0)

        options = [site for site in seen_from if site not in chosen and gain(site) > 0]
        if not options:
            return None
        best = max(options, key=gain)
        chosen.append(best)
        for sensor in seen_from[best]:
            if needed.get(sensor, 0) > 0:
                needed[sensor] -= 1
    return chosen
