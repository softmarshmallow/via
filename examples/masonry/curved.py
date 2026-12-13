"""Print a shared-section course schedule from a checkout: PYTHONPATH=lib python examples/masonry/curved.py."""

from dataclasses import asdict
import json

from masonry.curve import ArcPath, CuttableStock, PolylinePath, Reservation, plan_courses


def build_schedule():
    stock = CuttableStock(pitch_mm=800, min_cut_mm=200)
    path = PolylinePath(((0, 0), (1800, 0), (3400, 450), (5200, 450), (6800, 0), (8600, 0)))
    return {
        "path_with_opening": plan_courses(
            path, section_offsets_mm=(-160, 0, 160), stock=stock, course_count=2,
            reservations=(Reservation("opening", 3400, 4700),),
        ),
        "closed_arc": plan_courses(
            ArcPath(center_mm=(0, 0), radius_mm=1900),
            section_offsets_mm=(-160, 0, 160), stock=stock, course_count=2,
        ),
    }


if __name__ == "__main__":
    print(json.dumps({name: asdict(plan) for name, plan in build_schedule().items()},
                     sort_keys=True, allow_nan=False))
