"""One configurable member. Only the producer may select its asset."""


def generate(step):
    p = step.params
    step.out.instance("middle", p["panel"], (p["start"] + p["pitch"], 8000), face=180)
