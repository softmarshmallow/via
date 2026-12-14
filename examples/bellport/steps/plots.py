"""Independent narrow plots, sequenced along the fronts of the port."""


def lots():
    # Prefix, first frontage centre, normal turn, front widths, depth, use.
    for name, x, y, angle, widths, depth, use in [
        ("loggia", -16, 13.5, 90, [4.5] * 6, 8, "shop"),
        ("dyes", -32, 6, 90, [6, 7, 5, 8, 6, 7], 7, "timber"),
        ("drums", -49, 38, -90, [7, 6, 8, 6, 6], 8, "timber"),
        ("customs", -80, -1, 0, [10, 8, 7, 8, 9], 9, "counting"),
        ("ferry", 34, 0, 0, [7, 8, 6, 8, 7], 11, "counting"),
        ("spice", 40, 16, 0, [6, 7, 8, 6, 6], 10, "shopfront"),
        ("candle", 17, 22, -90, [6, 6], 11, "stucco"),
        ("school", -62, 46, 0, [9, 7, 7, 8, 6], 9, "stucco"),
        ("copper", 21, 50, 0, [8, 8, 6, 7, 8], 8, "stucco"),
        ("steps", -111, 67, 0, [9, 8, 10], 7, "hill"),
        ("hill", -80, 91, 0, [10, 7, 8, 7, 8, 6], 9, "hill"),
        ("garden", 49, 92, 0, [7, 8, 7, 9, 6], 10, "hill"),
        ("works", 82, 18, 0, [12, 9, 14], 14, "brick"),
        ("cloister", -42, 119, 0, [9, 8, 9], 10, "abbey"),
        ("pottery", 28, 117, 0, [8, 9, 8], 10, "hill"),
    ]:
        dx, dy = {0: (1, 0), 90: (0, 1), -90: (0, -1)}[angle]
        edge = -widths[0] / 2
        for i, width in enumerate(widths):
            centre = edge + width / 2
            yield (
                f"{name}_{i}",
                x + dx * centre,
                y + dy * centre,
                angle,
                width,
                depth,
                use,
                i == 0,
                i == len(widths) - 1,
            )
            edge += width


def generate(step):
    for key, x, y, face, *_ in lots():
        step.out.instance(key, "plot", at=(round(1000 * x), round(1000 * y)), face=face)
