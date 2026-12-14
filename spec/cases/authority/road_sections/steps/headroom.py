"""Two metres clear for this route, across its full width beneath the deck."""


def lint(step):
    points = [(x, y) for y in range(17, 24) for x in range(52, 61)]
    xs, ys = zip(*[(x * 1000, y * 1000) for x, y in points])
    ground = step.terrain_at(xs, ys)
    deck = step.sample("over.deck", xs, ys)
    if not all(ground["inside"]) or not all(deck["inside"]):
        step.error("missing", "feature.over", "missing crossing surface", "check the crossing bounds",
                   explain="The ground and the deck must both cover the crossing.")
        return
    gaps = (deck["z"] - ground["z"]).tolist()
    least = min(gaps)
    data = dict(centre_m=round(gaps[points.index((56, 20))], 4), least_m=round(least, 4), posts=len(gaps))
    if least < 2:
        step.error("low", "feature.over", "less than two metres clear", "raise the deck", data=data,
                   position=list(points[gaps.index(least)]), explain="This walk needs two metres of headroom.")
    else:
        step.info("clear", "feature.over", "two metres clear", "none needed", data=data,
                  explain="Deck height less the delivered terrain at each post under the crossing.")
