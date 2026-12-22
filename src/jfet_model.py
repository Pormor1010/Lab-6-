"""JFET transfer characteristic model (N-channel, Shockley).

Units convention (used consistently across the project):
- IDSS: mA
- ID:   mA
- VGS:  V
- VP:   V (negative for N-channel, VP = VGS(off) < 0)

Shockley equation (valid when VP <= VGS <= 0):
    ID = IDSS * (1 - VGS/VP)^2

Outside that range:
- VGS <= VP  -> cutoff, ID ~ 0
- VGS > 0    -> outside this lab's model scope (gate would conduct in real device)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict


@dataclass
class ValidationResult:
    ok: bool
    message: str


def validate_jfet_params(idss_ma: float, vp_v: float) -> ValidationResult:
    """Validate device parameters for an N-channel JFET."""
    if idss_ma <= 0:
        return ValidationResult(False, f"Invalid IDSS={idss_ma} mA: IDSS must be > 0.")
    if vp_v >= 0:
        return ValidationResult(
            False,
            f"Invalid VP={vp_v} V: for this lab's N-channel convention VP must be negative (VP < 0).",
        )
    return ValidationResult(True, "OK")


def classify_vgs(vgs_v: float, vp_v: float) -> str:
    """Return operating region label for a given VGS."""
    if vgs_v > 0:
        return "invalid_scope"  # outside lab scope (VGS > 0)
    if vgs_v <= vp_v:
        return "cutoff"
    return "active"  # VP < VGS <= 0


def shockley_id_ma(vgs_v: float, idss_ma: float, vp_v: float) -> Dict[str, object]:
    """Compute drain current using Shockley equation with range checks.

    Returns a dict with keys: id_ma, vgs_v, region, valid, message.
    """
    param_check = validate_jfet_params(idss_ma, vp_v)
    if not param_check.ok:
        return {
            "id_ma": None,
            "vgs_v": vgs_v,
            "region": "invalid_parameter",
            "valid": False,
            "message": param_check.message,
        }

    region = classify_vgs(vgs_v, vp_v)
    if region == "invalid_scope":
        return {
            "id_ma": None,
            "vgs_v": vgs_v,
            "region": region,
            "valid": False,
            "message": (
                f"VGS={vgs_v} V is outside lab scope (VGS > 0). "
                "Shockley model is not applied."
            ),
        }
    if region == "cutoff":
        return {
            "id_ma": 0.0,
            "vgs_v": vgs_v,
            "region": region,
            "valid": True,
            "message": "Cutoff: VGS <= VP, so ID is approximately 0 mA.",
        }

    # Active region: VP < VGS <= 0
    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    return {
        "id_ma": id_ma,
        "vgs_v": vgs_v,
        "region": "shockley_active",
        "valid": True,
        "message": "OK (Shockley model).",
    }


def generate_transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_start_v: float | None = None,
    vgs_end_v: float = 0.0,
    steps: int = 200,
) -> List[Dict[str, object]]:
    """Generate transfer-curve points from vgs_start_v to vgs_end_v.

    Default starts at VP (more negative) and ends at 0 V.
    """
    param_check = validate_jfet_params(idss_ma, vp_v)
    if not param_check.ok:
        raise ValueError(param_check.message)
    if steps < 2:
        raise ValueError("steps must be >= 2")

    start = vp_v if vgs_start_v is None else vgs_start_v
    end = vgs_end_v
    if start > end:
        start, end = end, start

    points: List[Dict[str, object]] = []
    for i in range(steps + 1):
        vgs = start + (end - start) * i / steps
        # clamp tiny floating noise around 0
        if abs(vgs) < 1e-12:
            vgs = 0.0
        result = shockley_id_ma(vgs, idss_ma, vp_v)
        points.append(result)
    return points
