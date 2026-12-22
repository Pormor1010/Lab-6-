"""Self-bias DC analysis for N-channel JFET.

Circuit (self-bias):
  VDD -> RD -> DRAIN (JFET) SOURCE -> RS -> GND
  GATE -> RG -> GND, IG ~ 0 => VG ~ 0, VGS = -ID*RS

Units convention (consistent with jfet_model.py):
- IDSS, IDQ: mA
- VP, VGSQ, VDS, VDD: V
- RD, RS: kOhm

With mA and kOhm, V = mA * kOhm (numerically convenient).
"""

from __future__ import annotations

from typing import Dict, Callable

from jfet_model import validate_jfet_params


def shockley_id_ma(vgs_v: float, idss_ma: float, vp_v: float) -> float:
    """Shockley transfer equation (assumes caller passed a valid active-range VGS)."""
    return idss_ma * (1 - (vgs_v / vp_v)) ** 2


def solve_self_bias_bisection(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    tol_ma: float = 1e-6,
    max_iter: int = 200,
) -> Dict[str, object]:
    """Solve self-bias Q-point by finding ID where Shockley(ID via VGS) - ID = 0.

    We use VGS = -ID*RS, and search ID in the physically meaningful range:
      - ID >= 0
      - ID <= IDSS
      - VGS = -ID*RS >= VP  =>  ID <= -VP/RS  (keeps Shockley valid, N-channel VP<0)

    Root is accepted only if resulting VGS is within [VP, 0] and saturation checks pass.
    """
    param_check = validate_jfet_params(idss_ma, vp_v)
    if not param_check.ok:
        return {"valid": False, "status": "invalid_parameter", "message": param_check.message}
    if vdd_v <= 0:
        return {"valid": False, "status": "invalid_parameter", "message": "VDD must be > 0 V."}
    if rd_kohm < 0 or rs_kohm <= 0:
        return {
            "valid": False,
            "status": "invalid_parameter",
            "message": "RD must be >= 0 kOhm and RS must be > 0 kOhm for self-bias.",
        }

    def f(id_ma: float) -> float:
        vgs = -id_ma * rs_kohm  # V (mA*kOhm)
        id_shockley = shockley_id_ma(vgs, idss_ma, vp_v)
        return id_shockley - id_ma

    # Physical search range: VGS must stay >= VP (Shockley active/cutoff boundary)
    id_max_by_vgs = (-vp_v) / rs_kohm  # from VGS = -ID*RS >= VP
    lo, hi = 0.0, min(float(idss_ma), float(id_max_by_vgs))
    if hi < 0:
        return {
            "valid": False,
            "status": "no_physical_root",
            "message": "Computed search range is empty. Check VP/RS values.",
        }

    f_lo, f_hi = f(lo), f(hi)

    # Check that a sign change exists (or near-root at boundary)
    root = None
    if abs(f_lo) <= tol_ma:
        root = lo
    elif abs(f_hi) <= tol_ma:
        root = hi
    elif f_lo * f_hi > 0:
        # No sign change in [0, IDSS] - report diagnostic
        # This can happen if parameters are inconsistent; return best-effort info.
        vgs_hi = -hi * rs_kohm
        return {
            "valid": False,
            "status": "no_physical_root",
            "message": (
                "No sign change found for ID in [0, IDSS]. "
                f"f(0)={f_lo:.6g} mA, f(IDSS)={f_hi:.6g} mA, VGS(IDSS)={vgs_hi:.6g} V. "
                "Check parameters/model range."
            ),
        }
    else:
        for _ in range(max_iter):
            mid = (lo + hi) / 2.0
            f_mid = f(mid)
            if abs(f_mid) <= tol_ma or (hi - lo) / 2.0 <= tol_ma:
                root = mid
                break
            if f_lo * f_mid < 0:
                hi, f_hi = mid, f_mid
            else:
                lo, f_lo = mid, f_mid
        if root is None:
            root = (lo + hi) / 2.0

    idq = root
    vgsq = -idq * rs_kohm
    vs = idq * rs_kohm
    vd = vdd_v - idq * rd_kohm
    vds = vd - vs  # = VDD - ID*(RD+RS)

    # Physical/model checks
    in_shockley_range = (vp_v <= vgsq <= 0.0 + 1e-9)
    saturation_ok = vds >= (vgsq - vp_v) - 1e-9

    warnings = []
    if not in_shockley_range:
        warnings.append(
            f"VGSQ={vgsq:.6g} V is outside Shockley range [{vp_v}, 0]."
        )
    if not saturation_ok:
        warnings.append(
            f"VDS={vds:.6g} V < VGS-VP={(vgsq - vp_v):.6g} V; saturation-model assumption may not hold."
        )
    if vds < 0:
        warnings.append(f"VDS={vds:.6g} V is negative; operating point is not physically valid.")

    valid = in_shockley_range and saturation_ok and vds >= 0
    if valid:
        status = "valid_saturation_q_point"
        message = "Q-point is within Shockley range and satisfies saturation condition."
    else:
        status = "warning_model_not_applicable"
        message = "Model assumptions not satisfied; result is not a reliable saturation Q-point. " + " ".join(warnings)

    return {
        "valid": valid,
        "status": status,
        "message": message,
        "inputs": {
            "VDD_V": vdd_v,
            "RD_kOhm": rd_kohm,
            "RS_kOhm": rs_kohm,
            "IDSS_mA": idss_ma,
            "VP_V": vp_v,
        },
        "q_point": {
            "IDQ_mA": idq,
            "VGSQ_V": vgsq,
            "VS_V": vs,
            "VD_V": vd,
            "VDS_V": vds,
        },
        "checks": {
            "in_shockley_range_VP_le_VGS_le_0": in_shockley_range,
            "saturation_VDS_ge_VGS_minus_VP": saturation_ok,
            "vds_non_negative": vds >= 0,
            "saturation_limit_VGS_minus_VP_V": (vgsq - vp_v),
        },
    }


def format_q_point(result: Dict[str, object]) -> str:
    """Human-readable report."""
    if not result.get("q_point"):
        return f"ERROR: {result.get('message')}"
    q = result["q_point"]
    c = result["checks"]
    lines = [
        "Self-bias Q-point (N-channel JFET)",
        f"  IDQ  = {q['IDQ_mA']:.6g} mA",
        f"  VGSQ = {q['VGSQ_V']:.6g} V",
        f"  VS   = {q['VS_V']:.6g} V",
        f"  VD   = {q['VD_V']:.6g} V",
        f"  VDS  = {q['VDS_V']:.6g} V",
        "Checks:",
        f"  VP <= VGS <= 0 ? {c['in_shockley_range_VP_le_VGS_le_0']}",
        f"  VDS >= VGS-VP ?  {c['saturation_VDS_ge_VGS_minus_VP']} (limit = {c['saturation_limit_VGS_minus_VP_V']:.6g} V)",
        f"Status: {result['status']}",
        f"Message: {result['message']}",
    ]
    return "\n".join(lines)
