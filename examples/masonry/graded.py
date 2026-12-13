"""Compare the three masonry grade modes over one synthetic terrain cross section."""

from masonry.curve import (
    CuttableStock,
    PolylinePath,
    Reservation,
    plan_grade_courses,
    sample_terrain,
)


def heights(points):
    """Synthetic field in millimetres with a bank and a shallow longitudinal crest."""
    return [0.15 * min(x, 12800 - x) + 0.35 * y for x, y in points]


def main():
    path = PolylinePath(((0, 0), (6400, 0), (12800, 1550)))
    offsets = (-200, 0, 200)
    terrain = sample_terrain(
        path,
        section_offsets_mm=offsets,
        sample_heights_mm=heights,
        max_section_step_mm=150,
        micro_relief_mm=15,
        max_grade=1,
    )
    for mode in ("embedded", "stepped", "raked"):
        plan = plan_grade_courses(
            path,
            profile=terrain,
            section_offsets_mm=offsets,
            stock=CuttableStock(1000, 250),
            reservations=(Reservation("opening", 5600, 7100),),
            course_height_mm=240,
            wall_height_mm=900,
            embedment_mm=80,
            mode=mode,
        )
        print(f"{mode}: {len(plan.courses)} levels, {len(plan.coping)} coping pieces")
        print("  from–to (m)     footing band (m)   crest (m)")
        for piece in plan.coping:
            a, b = piece.piece.from_mm, piece.piece.to_mm
            foundation = [
                p.bottom_mm[0]
                for tier in plan.courses
                for p in tier
                if p.foundation and p.piece.from_mm < b and a < p.piece.to_mm
            ]
            low, high = min(foundation), max(foundation)
            print(
                f"  {a / 1000:6.2f}–{b / 1000:5.2f}    {low / 1000:5.2f}–{high / 1000:5.2f}        "
                f"{piece.top_mm[0] / 1000:5.2f}–{piece.top_mm[-1] / 1000:5.2f}"
            )


if __name__ == "__main__":
    main()
