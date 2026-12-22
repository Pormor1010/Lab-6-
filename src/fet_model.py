"""Generic FET DC model for Lab 06 (N-channel).

Supports:
- JFET (Shockley):      ID = IDSS * (1 - VGS/VP)^2
- d-MOSFET (Shockley):  ID = IDSS * (1 - VGS/VP)^2  (VGS can be positive)
- e-MOSFET (square-law):ID = K * (VGS - VT)^2        (VGS > VT)

Units convention:
- IDSS, ID, IDQ: mA
- VP, VT, VGS, VDS, VDD, VG: V
- RD, RS, R1, R2, RG: kOhm
- K: mA/V^2

With mA and kOhm, V = mA * kOhm.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional


DEVICE_JFET = "jfet"
DEVICE_DMOS = "dmos"
DEVICE_EMOS = "emos"

BIAS_FIXED = "fixed"
BIAS_SELF = "self"
BIAS_DIVIDER = "divider"
BIAS_FEEDBACK = "feedback"  # drain-to-gate feedback

CASE_INFO = {
    "EE01": {"device": DEVICE_JFET, "bias": BIAS_FIXED, "label": "JFET Fixed Bias"},
    "EE02": {"device": DEVICE_JFET, "bias": BIAS_SELF, "label": "JFET Self-Bias"},
    "EE03": {"device": DEVICE_JFET, "bias": BIAS_DIVIDER, "label": "JFET Voltage-Divider Bias"},
    "EE04": {"device": DEVICE_DMOS, "bias": BIAS_FIXED, "label": "d-MOSFET Fixed Bias"},
    "EE05": {"device": DEVICE_DMOS, "bias": BIAS_SELF, "label": "d-MOSFET Self-Bias"},
    "EE06": {"device": DEVICE_DMOS, "bias": BIAS_DIVIDER, "label": "d-MOSFET Voltage-Divider Bias"},
    "EE07": {"device": DEVICE_EMOS, "bias": BIAS_FIXED, "label": "e-MOSFET Fixed Bias"},
    "EE08": {"device": DEVICE_EMOS, "bias": BIAS_DIVIDER, "label": "e-MOSFET Voltage-Divider Bias"},
    "EE09": {"device": DEVICE_EMOS, "bias": BIAS_FEEDBACK, "label": "e-MOSFET Drain Feedback Bias"},
}


def validate_common(vdd: float, rd: float, rs: float) -> Optional[str]:
    if not math.isfinite(vdd) or vdd <= 0:
        return "VDD ต้องมากกว่า 0 V (Input Invalid)"
    if not math.isfinite(rd) or rd < 0:
        return "RD ต้องมากกว่าหรือเท่ากับ 0 kΩ (Input Invalid)"
    if not math.isfinite(rs) or rs < 0:
        return "RS ต้องมากกว่าหรือเท่ากับ 0 kΩ (Input Invalid)"
    return None


def validate_shockley_device(idss: float, vp: float, device: str) -> Optional[str]:
    if not math.isfinite(idss) or idss <= 0:
        return "IDSS ต้องมากกว่า 0 mA (Input Invalid)"
    if not math.isfinite(vp) or vp >= 0:
        return "VP = VGS(off) ต้องเป็นค่าลบสำหรับ N-channel (Input Invalid)"
    if device not in (DEVICE_JFET, DEVICE_DMOS):
        return "ชนิดอุปกรณ์ไม่ตรงกับโมเดล Shockley"
    return None


def validate_emos(vt: float, k: float) -> Optional[str]:
    if not math.isfinite(vt) or vt <= 0:
        return "VT ต้องมากกว่า 0 V สำหรับ e-MOSFET (Input Invalid)"
    if not math.isfinite(k) or k <= 0:
        return "K ต้องมากกว่า 0 mA/V² (Input Invalid)"
    return None


def shockley_id(vgs: float, idss: float, vp: float) -> float:
    return idss * (1.0 - vgs / vp) ** 2


def emos_id(vgs: float, vt: float, k: float) -> float:
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def solve_quadratic(a: float, b: float, c: float) -> List[float]:
    eps = 1e-12
    if abs(a) < eps:
        if abs(b) < eps:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if disc < 0:
        disc = 0.0
    s = math.sqrt(disc)
    return [(-b - s) / (2 * a), (-b + s) / (2 * a)]


def bias_vg(bias: str, vdd: float, r1: float, r2: float, vg_fixed: float, id_candidate: Optional[float], rd: float) -> float:
    if bias == BIAS_FIXED:
        return vg_fixed
    if bias == BIAS_SELF:
        return 0.0
    if bias == BIAS_DIVIDER:
        denom = r1 + r2
        if denom <= 0:
            return float("nan")
        return vdd * r2 / denom
    if bias == BIAS_FEEDBACK:
        # For source grounded, VGS ~= VD = VDD - ID*RD. VG is effectively VD.
        if id_candidate is None:
            return float("nan")
        return vdd - id_candidate * rd
    return float("nan")


def solve_shockley_case(device: str, bias: str, params: Dict[str, float]) -> Dict[str, object]:
    vdd = params.get("vdd", 0.0)
    rd = params.get("rd", 0.0)
    rs = params.get("rs", 0.0)
    idss = params.get("idss", 0.0)
    vp = params.get("vp", 0.0)
    vg_fixed = params.get("vg", 0.0)
    r1 = params.get("r1", 0.0)
    r2 = params.get("r2", 0.0)

    err = validate_common(vdd, rd, rs)
    if err:
        return error_result(device, bias, params, err)
    err = validate_shockley_device(idss, vp, device)
    if err:
        return error_result(device, bias, params, err)
    if bias == BIAS_DIVIDER:
        if not math.isfinite(r1) or not math.isfinite(r2) or r1 <= 0 or r2 <= 0:
            return error_result(device, bias, params, "R1 และ R2 ต้องมากกว่า 0 kΩ สำหรับ Voltage Divider (Input Invalid)")
    if bias == BIAS_FIXED and not math.isfinite(vg_fixed):
        return error_result(device, bias, params, "VG ไม่ถูกต้อง (Input Invalid)")
    if bias == BIAS_FEEDBACK:
        return error_result(device, bias, params, "Drain Feedback ในแลบนี้กำหนดสำหรับ e-MOSFET (Input Invalid)")

    # Determine VG (constant for fixed/self/divider)
    if bias == BIAS_FIXED:
        vg = vg_fixed
    elif bias == BIAS_SELF:
        vg = 0.0
    elif bias == BIAS_DIVIDER:
        vg = vdd * r2 / (r1 + r2)
    else:
        return error_result(device, bias, params, "รูปแบบ Bias ไม่รองรับ (Input Invalid)")

    # Cutoff with ID=0 => VS=0, VGS=VG, VD=VDD, VDS=VDD
    if vg <= vp + 1e-9:
        return make_candidate(device, bias, vdd, rd, rs, idss, vp, None, None,
                              vg, r1, r2, vg, 0.0, 0.0, vdd, vdd)

    # Solve for VGS
    roots: List[float] = []
    if abs(rs) < 1e-12:
        # VGS = VG
        roots = [vg]
    else:
        # RS*IDSS/VP^2 * (VGS-VP)^2 + VGS - VG = 0
        C = rs * idss / (vp * vp)
        a = C
        b = (-2 * C * vp + 1)
        c = (C * vp * vp - vg)
        roots = solve_quadratic(a, b, c)

    candidates = []
    for vgs in roots:
        idq = shockley_id(vgs, idss, vp)
        vs = idq * rs
        vd = vdd - idq * rd
        vds = vdd - idq * (rd + rs)
        candidates.append(make_candidate(device, bias, vdd, rd, rs, idss, vp, None, None, vg, r1, r2, vgs, idq, vs, vd, vds))

    if not candidates:
        return error_result(device, bias, params, "ไม่มี Physical Root ที่ใช้ได้ (สมการไม่ให้คำตอบจริง)", vg=vg)

    # choose best candidate
    chosen = pick_best_shockley(candidates, device)
    return chosen


def make_candidate(device, bias, vdd, rd, rs, idss, vp, vt, k, vg, r1, r2, vgs, idq, vs, vd, vds) -> Dict[str, object]:
    checks = {}
    warnings = []
    status = "VALID_SATURATION_Q_POINT"
    valid = True

    # basic numeric sanity
    if not all(math.isfinite(x) for x in [vgs, idq, vs, vd, vds]):
        return {
            "valid": False, "status": "INPUT_INVALID", "message": "ค่าที่คำนวณไม่เป็นจำนวนจริง (Input Invalid)",
            "q_point": {"IDQ_mA": idq, "VGSQ_V": vgs, "VS_V": vs, "VD_V": vd, "VDS_V": vds, "VG_V": vg},
            "checks": {}, "inputs": pack_inputs(device,bias,vdd,rd,rs,idss,vp,vt,k,vg,r1,r2),
            "device": device, "bias": bias,
        }

    if device in (DEVICE_JFET, DEVICE_DMOS):
        # cutoff / range
        if vgs <= vp + 1e-9:
            # cutoff boundary or below
            checks["in_shockley_active_range"] = False
            checks["cutoff"] = True
            status = "CUTOFF"
            valid = False
            warnings.append(f"VGS={vgs:.6g} V <= VP={vp:.6g} V จึงอยู่ในภาวะ Cutoff (ID≈0)")
            # For cutoff report ID as 0 in effect? but keep computed for transparency
        else:
            checks["cutoff"] = False
            # JFET must not use VGS > 0 without constraint (out of scope / invalid for reverse gate)
            if device == DEVICE_JFET and vgs > 1e-9:
                checks["in_shockley_active_range"] = False
                status = "INPUT_INVALID"
                valid = False
                warnings.append(f"JFET N-channel ไม่ควรทำงานที่ VGS={vgs:.6g} V > 0 (เกตจะเอนไบแอสไปข้างหน้า/นอกขอบเขตโมเดล Shockley ในแลบนี้)")
            else:
                checks["in_shockley_active_range"] = True

        # saturation condition
        sat_limit = vgs - vp
        sat_ok = vds >= sat_limit - 1e-9
        checks["saturation_VDS_ge_VGS_minus_VP"] = sat_ok
        checks["saturation_limit_V"] = sat_limit
        if valid and not sat_ok:
            status = "OPERATING_REGION_NOT_SATURATED"
            valid = False
            warnings.append(f"VDS={vds:.6g} V < VGS-VP={sat_limit:.6g} V (Operating Region ไม่ผ่าน: ไม่อยู่ใน Saturation ตามสมมติฐาน Shockley)")

    elif device == DEVICE_EMOS:
        if vgs <= vt + 1e-9:
            checks["above_threshold"] = False
            checks["cutoff"] = True
            status = "CUTOFF"
            valid = False
            warnings.append(f"VGS={vgs:.6g} V <= VT={vt:.6g} V จึง Cutoff (ID=0)")
        else:
            checks["above_threshold"] = True
            checks["cutoff"] = False
        sat_limit = vgs - vt
        sat_ok = vds >= sat_limit - 1e-9
        checks["saturation_VDS_ge_VGS_minus_VT"] = sat_ok
        checks["saturation_limit_V"] = sat_limit
        if valid and not sat_ok:
            status = "OPERATING_REGION_NOT_SATURATED"
            valid = False
            warnings.append(f"VDS={vds:.6g} V < VGS-VT={sat_limit:.6g} V (Operating Region ไม่ผ่าน: ไม่อยู่ใน Saturation ตามแบบจำลอง square-law)")

    checks["vds_non_negative"] = vds >= -1e-9
    if valid and vds < -1e-9:
        status = "NO_PHYSICAL_ROOT"
        valid = False
        warnings.append(f"VDS={vds:.6g} V เป็นลบ (ไม่สมเหตุสมผลทางฟิสิกส์)")

    checks["id_non_negative"] = idq >= -1e-9
    if valid and idq < -1e-9:
        status = "NO_PHYSICAL_ROOT"
        valid = False
        warnings.append(f"ID={idq:.6g} mA เป็นลบ (ไม่สมเหตุสมผลทางฟิสิกส์)")

    if status == "VALID_SATURATION_Q_POINT":
        message = "จุดทำงานอยู่ในช่วงที่แบบจำลองใช้ได้ (Saturation) และคำนวณจาก Input ปัจจุบัน"
    elif status == "CUTOFF":
        message = "อุปกรณ์อยู่ในภาวะ Cutoff: " + " ".join(warnings)
    elif status == "OPERATING_REGION_NOT_SATURATED":
        message = "Operating Region ไม่ผ่าน: " + " ".join(warnings) + " ไม่ยืนยันว่าเป็น Q-point ที่ใช้งานได้จริง"
    elif status == "NO_PHYSICAL_ROOT":
        message = "ไม่มี Physical Root ที่ใช้ได้: " + " ".join(warnings)
    elif status == "INPUT_INVALID":
        message = "Input Invalid: " + " ".join(warnings)
    else:
        message = "คำเตือน: " + " ".join(warnings)

    return {
        "valid": valid,
        "status": status,
        "message": message,
        "device": device,
        "bias": bias,
        "inputs": pack_inputs(device, bias, vdd, rd, rs, idss, vp, vt, k, vg, r1, r2),
        "q_point": {
            "IDQ_mA": idq,
            "VGSQ_V": vgs,
            "VG_V": vg,
            "VS_V": vs,
            "VD_V": vd,
            "VDS_V": vds,
        },
        "checks": checks,
    }


def pack_inputs(device,bias,vdd,rd,rs,idss,vp,vt,k,vg,r1,r2):
    d = {"VDD_V": vdd, "RD_kOhm": rd, "RS_kOhm": rs}
    if device in (DEVICE_JFET, DEVICE_DMOS):
        d.update({"IDSS_mA": idss, "VP_V": vp})
    if device == DEVICE_EMOS:
        d.update({"VT_V": vt, "K_mA_per_V2": k})
    if bias == BIAS_FIXED:
        d["VG_V"] = vg
    if bias == BIAS_DIVIDER:
        d.update({"R1_kOhm": r1, "R2_kOhm": r2, "VG_divider_V": vg})
    if bias == BIAS_FEEDBACK:
        d["RG_note"] = "Gate ต่อ Drain ผ่าน RG (IG≈0), VG≈VD"
    return d


def pick_best_shockley(candidates: List[Dict[str, object]], device: str) -> Dict[str, object]:
    # prefer valid saturation
    valids = [c for c in candidates if c.get("status") == "VALID_SATURATION_Q_POINT"]
    if valids:
        valids.sort(key=lambda c: abs(c["q_point"]["IDQ_mA"]))
        return valids[0]

    # Prefer an actual bias intersection that exists but fails saturation/region.
    # This is important for cases like EE02 with too-low VDD: the transfer/bias
    # intersection is real (VGS=-2V, ID=2mA) but VDS is too small for saturation.
    region = [c for c in candidates if c.get("status") == "OPERATING_REGION_NOT_SATURATED"]
    if region:
        # prefer the one whose VGS is on the active side of the transfer curve
        region.sort(key=lambda c: (
            0 if (c["checks"].get("in_shockley_active_range") is True or (c["q_point"]["VGSQ_V"] > c["inputs"].get("VP_V", -999))) else 1,
            abs(c["q_point"]["IDQ_mA"])
        ))
        return region[0]

    # cutoff (real state)
    cutoffs = [c for c in candidates if c.get("status") == "CUTOFF"]
    if cutoffs:
        c = dict(cutoffs[0])
        qp = dict(c["q_point"])
        qp["IDQ_mA"] = 0.0
        qp["VS_V"] = 0.0
        qp["VD_V"] = c["inputs"]["VDD_V"]
        qp["VDS_V"] = c["inputs"]["VDD_V"]
        # keep VGSQ as-is (e.g. fixed VG). For self-bias cutoff, VGS would be 0V ideally; keep computed.
        c["q_point"] = qp
        return c

    # input/other
    invalids = [c for c in candidates if c.get("status") in ("INPUT_INVALID","NO_PHYSICAL_ROOT")]
    if invalids:
        return invalids[0]
    return candidates[0]


def solve_emos_case(device: str, bias: str, params: Dict[str, float]) -> Dict[str, object]:
    vdd = params.get("vdd", 0.0)
    rd = params.get("rd", 0.0)
    rs = params.get("rs", 0.0)
    vt = params.get("vt", 0.0)
    k = params.get("k", 0.0)
    vg_fixed = params.get("vg", 0.0)
    r1 = params.get("r1", 0.0)
    r2 = params.get("r2", 0.0)

    err = validate_common(vdd, rd, rs)
    if err:
        return error_result(device, bias, params, err)
    err = validate_emos(vt, k)
    if err:
        return error_result(device, bias, params, err)
    if bias == BIAS_DIVIDER:
        if not math.isfinite(r1) or not math.isfinite(r2) or r1 <= 0 or r2 <= 0:
            return error_result(device, bias, params, "R1 และ R2 ต้องมากกว่า 0 kΩ สำหรับ Voltage Divider (Input Invalid)")
    if bias == BIAS_SELF:
        return error_result(device, bias, params, "Self-Bias ไม่เหมาะสำหรับ e-MOSFET ในแบบจำลองพื้นฐานนี้ (VG=0 ทำให้ VGS=-ID*RS ไม่ถึง VT)")

    # determine VG / relation
    if bias == BIAS_FIXED:
        vg = vg_fixed
        if not math.isfinite(vg):
            return error_result(device, bias, params, "VG ไม่ถูกต้อง (Input Invalid)")
        if vg <= vt + 1e-9:
            return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vg,0.0,0.0,vdd,vdd)
        # VGS = VG - ID*RS; if RS==0 simple
        if abs(rs) < 1e-12:
            vgs = vg
            idq = emos_id(vgs, vt, k)
            vs = 0.0
            vd = vdd - idq * rd
            vds = vd - vs
            return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vgs,idq,vs,vd,vds)
        else:
            # solve RS*K*(VGS-VT)^2 + VGS - VG = 0
            D = rs * k
            roots = solve_quadratic(D, (-2*D*vt + 1), (D*vt*vt - vg))
            # include cutoff candidate if none above threshold
            candidates = []
            for vgs in roots:
                idq = emos_id(vgs, vt, k) if vgs > vt else k*(vgs-vt)**2  # formula value; cutoff handled by checks
                if vgs <= vt:
                    idq = 0.0
                vs = idq * rs
                vd = vdd - idq * rd
                vds = vdd - idq * (rd + rs)
                candidates.append(make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vgs,idq,vs,vd,vds))
            if not candidates:
                # maybe cutoff directly
                vgs = vg
                return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vgs,0.0,0.0,vdd,vdd)
            return pick_best_emos(candidates)

    elif bias == BIAS_DIVIDER:
        vg = vdd * r2 / (r1 + r2)
        if vg <= vt + 1e-9:
            return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vg,0.0,0.0,vdd,vdd)
        if abs(rs) < 1e-12:
            vgs = vg
            idq = emos_id(vgs, vt, k)
            vs = 0.0
            vd = vdd - idq * rd
            vds = vd
            return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vgs,idq,vs,vd,vds)
        D = rs * k
        roots = solve_quadratic(D, (-2*D*vt + 1), (D*vt*vt - vg))
        candidates = []
        for vgs in roots:
            idq = 0.0 if vgs <= vt else k*(vgs-vt)**2
            vs = idq * rs
            vd = vdd - idq * rd
            vds = vdd - idq * (rd + rs)
            candidates.append(make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vgs,idq,vs,vd,vds))
        if not candidates:
            return make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg,r1,r2,vg,0.0,0.0,vdd,vdd)
        return pick_best_emos(candidates)

    elif bias == BIAS_FEEDBACK:
        # Drain-to-gate feedback: gate tied to drain through RG (IG≈0), so VG = VD.
        # VGS = VG - VS = (VDD - ID*RD) - ID*RS = VDD - ID*(RD+RS)
        rtot = rd + rs
        if abs(rtot) < 1e-12:
            return error_result(device, bias, params, "RD+RS ต้องมากกว่า 0 kΩ สำหรับ Drain Feedback Bias (Input Invalid)")
        D = rtot * k
        # from VGS = VDD - K*(VGS-VT)^2*(RD+RS)  (ON region, VGS > VT)
        roots = solve_quadratic(D, (-2*D*vt + 1), (D*vt*vt - vdd))
        candidates = []
        for vgs_root in roots:
            if vgs_root <= vt + 1e-9:
                # root is not in ON region; skip (cutoff handled separately)
                continue
            idq = k * (vgs_root - vt) ** 2
            vs = idq * rs
            vd = vdd - idq * rd
            vgs_actual = vd - vs  # should equal vgs_root
            vds = vd - vs
            vg_eff = vd
            candidates.append(make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vg_eff,r1,r2,vgs_actual,idq,vs,vd,vds))
        # cutoff candidate: ID=0 => VD=VDD, VS=0, VGS=VDD
        vgs_c = vdd
        vd_c = vdd
        cutoff_candidate = make_candidate(device,bias,vdd,rd,rs,None,None,vt,k,vd_c,r1,r2,vgs_c,0.0,0.0,vd_c,vd_c)
        if not candidates:
            return cutoff_candidate
        best = pick_best_emos(candidates)
        if best.get('status') == 'VALID_SATURATION_Q_POINT':
            return best
        return best

    return error_result(device, bias, params, "รูปแบบ Bias ไม่รองรับสำหรับ e-MOSFET (Input Invalid)")


def pick_best_emos(candidates: List[Dict[str, object]]) -> Dict[str, object]:
    valids = [c for c in candidates if c.get("status") == "VALID_SATURATION_Q_POINT"]
    if valids:
        # physical root for e-MOSFET is usually the one with VGS > VT and reasonable current
        valids.sort(key=lambda c: c["q_point"]["IDQ_mA"])
        return valids[0]
    region = [c for c in candidates if c.get("status") == "OPERATING_REGION_NOT_SATURATED"]
    if region:
        return region[0]
    cutoffs = [c for c in candidates if c.get("status") == "CUTOFF"]
    if cutoffs:
        c = cutoffs[0].copy()
        qp = c["q_point"].copy()
        qp["IDQ_mA"] = 0.0
        qp["VS_V"] = 0.0
        qp["VD_V"] = c["inputs"]["VDD_V"]
        qp["VDS_V"] = c["inputs"]["VDD_V"]
        c["q_point"] = qp
        return c
    return candidates[0]


def error_result(device, bias, params, message, vg=None):
    return {
        "valid": False,
        "status": "INPUT_INVALID",
        "message": message,
        "device": device,
        "bias": bias,
        "inputs": params,
        "q_point": None,
        "checks": {},
    }


def solve_case(case_id: str, params: Dict[str, float]) -> Dict[str, object]:
    info = CASE_INFO.get(case_id)
    if not info:
        return error_result("unknown", "unknown", params, f"ไม่รู้จักกรณี {case_id}")
    device = info["device"]
    bias = info["bias"]
    if device in (DEVICE_JFET, DEVICE_DMOS):
        r = solve_shockley_case(device, bias, params)
    else:
        r = solve_emos_case(device, bias, params)
    r["case_id"] = case_id
    r["case_label"] = info["label"]
    return r
