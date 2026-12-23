"""A producer without a per-instance assignment option."""


def generate(step):
    p = step.params
    step.out.instance("middle", "panel", (p["start"] + p["pitch"], 8000), face=180)
