"""Authoring-time layout, fitting, and checks for masonry."""

from .grade import (
    GradeDiagnostic,
    GradePiece,
    GradePlan,
    TerrainProfile,
    TerrainSample,
    plan_grade_courses,
    sample_terrain,
)
from .infill import fit_opening_course
from .insert import InsertSeat, check_insert
from .meeting import check_contact, fit_between, solid_intervals
from .outline import cut_outlines, triangulate_face
from .planner import (
    ArcPath,
    CoursePiece,
    CoursePlan,
    CuttableStock,
    PolylinePath,
    Reservation,
    Section,
    plan_courses,
)
from .profile import Arch, cut_opening
from .support import SupportGraph, SupportPolicy, SupportRegion, SupportResult

__all__ = [
    "ArcPath",
    "Arch",
    "CoursePiece",
    "CoursePlan",
    "CuttableStock",
    "GradeDiagnostic",
    "GradePiece",
    "GradePlan",
    "InsertSeat",
    "PolylinePath",
    "Reservation",
    "Section",
    "SupportGraph",
    "SupportPolicy",
    "SupportRegion",
    "SupportResult",
    "TerrainProfile",
    "TerrainSample",
    "check_contact",
    "check_insert",
    "cut_opening",
    "cut_outlines",
    "fit_between",
    "fit_opening_course",
    "plan_courses",
    "plan_grade_courses",
    "sample_terrain",
    "solid_intervals",
    "triangulate_face",
]
