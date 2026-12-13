"""Broadleaf demo compatibility entry point."""

from vegetation.appearance import broadleaf_model


def model(axes, *, seed=17, look="stylized", bark_tint=None):
    """Export the selected broadleaf treatment, defaulting to the demo's stylized look."""
    return broadleaf_model(axes, seed=seed, look=look, bark_tint=bark_tint)
