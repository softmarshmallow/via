def lint(step):
    features = step.features("*")
    assert features.names == ["band", "pair", "point"]
    outer, *holes = features.rings(0)[0]
    pair = features.rings(1)
    assert outer[0].tolist() == [1500, 4000]
    # The four half-metre crossings around (4, 4), starting at the west vertex.
    clockwise = [ring.tolist() for ring in holes] == [
        [[3500, 4000], [4000, 4500], [4500, 4000], [4000, 3500]]
    ]
    step.info("shape", "step." + step.id, "read the region rings", "nothing to do",
              data={"holes": len(holes), "pieces": len(pair), "clockwise": clockwise,
                    "point": features.points(2)[0].tolist()},
              explain="The plain command and worker see the same pieces and rings.")
