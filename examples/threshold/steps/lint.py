"""A local landing needs a three metre approach to its own exit."""


def lint(step):
    features = step.features("*")
    approach = features.points(features.names.index("approach"))
    sill = features.points(features.names.index("sill"))[0]
    hint = "End the three metre local approach at sill."
    if (
        len(approach) != 2
        or abs(approach[1] - approach[0]).sum() != 3000
        or not (approach[1] == sill).all()
    ):
        step.error(
            "approach",
            "feature.approach",
            "Check the local approach.",
            hint,
            explain="The landing ends at this building's exit.",
        )
    else:
        step.info(
            "approach",
            "feature.approach",
            "Local approach meets sill.",
            hint,
            explain="A parent must still check the crossing.",
        )
