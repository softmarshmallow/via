"""Work out the shared course lines from the opening the author holds."""

def generate(step):
    step.out.feature("baseline", path=[(2000, 4000), (8000, 4000)])
    step.out.feature("rampart", path=[(2000, 8000), (5594, 10708)])
    opening = {"id": "opening", "from_mm": step.params["opening_from_mm"],
               "to_mm": step.params["opening_to_mm"]}
    step.out.feature("lines", kind="masonry_layout", at=(2000, 4000), lines=[
        {"id": "wall_lower", "path": "layout#baseline", "kit": "parts/block",
         "support": "footing.top", "course": 0, "reservations": [opening]},
        {"id": "wall_upper", "path": "layout#baseline", "kit": "parts/block",
         "support": "bed.top", "course": 1, "reservations": [opening]},
        {"id": "rail", "path": "layout#rampart", "kit": "parts/rail"},
    ])
