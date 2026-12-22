"""CLI entry point for Lab 05 JFET Analyzer.

Examples:
  py -3 src/main.py transfer --idss 8 --vp -4
  py -3 src/main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
  py -3 src/main.py plot --idss 8 --vp -4 --out outputs/transfer_curve.png
"""

from __future__ import annotations

import argparse
import csv
import os
import sys

# allow running as: py -3 src/main.py ...
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from jfet_model import generate_transfer_curve, shockley_id_ma, validate_jfet_params
from self_bias import solve_self_bias_bisection, format_q_point


def cmd_transfer(args: argparse.Namespace) -> int:
    check = validate_jfet_params(args.idss, args.vp)
    if not check.ok:
        print(f"ERROR: {check.message}")
        return 2

    vgs_start = args.vp if args.vgs_start is None else args.vgs_start
    vgs_end = args.vgs_end

    print(f"Transfer Characteristic (N-channel JFET)")
    print(f"Inputs: IDSS={args.idss} mA, VP={args.vp} V, VGS range=[{vgs_start} V, {vgs_end} V]")
    print()
    print(f"{'VGS (V)':>10} {'ID (mA)':>12} {'Region':>18} {'Note'}")
    print("-" * 72)

    # show a few sample points including key cases
    sample_vgs = [0.0, -0.5, -1.0, -2.0, -3.0, -4.0, args.vp]
    sample_vgs = sorted(set([v for v in sample_vgs if vgs_start - 1e-9 <= v <= vgs_end + 1e-9]))
    for vgs in sample_vgs:
        r = shockley_id_ma(vgs, args.idss, args.vp)
        id_str = f"{r['id_ma']:.6g}" if r["id_ma"] is not None else "-"
        print(f"{vgs:>10.4g} {id_str:>12} {str(r['region']):>18} {r['message']}")

    if args.csv:
        points = generate_transfer_curve(args.idss, args.vp, args.vgs_start, args.vgs_end, steps=args.steps)
        os.makedirs(os.path.dirname(args.csv) or ".", exist_ok=True)
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["vgs_v", "id_ma", "region", "valid", "message"])
            w.writeheader()
            for p in points:
                w.writerow(p)
        print()
        print(f"Saved {len(points)} points to {args.csv}")
    return 0


def cmd_self_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias_bisection(
        vdd_v=args.vdd,
        rd_kohm=args.rd,
        rs_kohm=args.rs,
        idss_ma=args.idss,
        vp_v=args.vp,
    )
    print(format_q_point(result))
    return 0 if result.get("valid") else 1


def cmd_plot(args: argparse.Namespace) -> int:
    try:
        import matplotlib.pyplot as plt
    except Exception as e:
        print("ERROR: matplotlib is required for plotting.")
        print(f"Import error: {e}")
        print("Install with: py -3 -m pip install matplotlib")
        return 2

    check = validate_jfet_params(args.idss, args.vp)
    if not check.ok:
        print(f"ERROR: {check.message}")
        return 2

    points = generate_transfer_curve(args.idss, args.vp, args.vgs_start, args.vgs_end, steps=args.steps)
    xs = [p["vgs_v"] for p in points]
    ys = [p["id_ma"] for p in points]

    plt.figure(figsize=(8, 5))
    plt.plot(xs, ys, linewidth=2, label=f"IDSS={args.idss} mA, VP={args.vp} V")
    plt.axhline(0, color="gray", linewidth=0.8)
    plt.axvline(0, color="gray", linewidth=0.8)
    plt.axvline(args.vp, color="tab:red", linestyle="--", linewidth=1, label=f"VP = {args.vp} V")
    plt.title("N-channel JFET Transfer Characteristic (Shockley)")
    plt.xlabel("VGS (V)")
    plt.ylabel("ID (mA)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    plt.savefig(args.out, dpi=150)
    # also show when interactive; safe to skip in non-interactive
    print(f"Saved plot: {args.out}")
    print(f"Points: {len(points)} (VGS from {xs[0]:.6g} V to {xs[-1]:.6g} V)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="N-channel JFET Transfer & Self-Bias Analyzer (Lab 05)")
    sub = p.add_subparsers(dest="command", required=True)

    pt = sub.add_parser("transfer", help="Show transfer characteristic sample points")
    pt.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    pt.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative for N-channel")
    pt.add_argument("--vgs-start", type=float, default=None, help="Start VGS (V). Default: VP")
    pt.add_argument("--vgs-end", type=float, default=0.0, help="End VGS (V). Default: 0")
    pt.add_argument("--steps", type=int, default=200, help="Number of points for CSV output")
    pt.add_argument("--csv", type=str, default=None, help="Optional CSV output path")
    pt.set_defaults(func=cmd_transfer)

    pb = sub.add_parser("self-bias", help="Solve self-bias Q-point")
    pb.add_argument("--vdd", type=float, required=True, help="VDD in V")
    pb.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    pb.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    pb.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    pb.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative")
    pb.set_defaults(func=cmd_self_bias)

    pp = sub.add_parser("plot", help="Plot transfer curve and save PNG")
    pp.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    pp.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative")
    pp.add_argument("--vgs-start", type=float, default=None, help="Start VGS (V). Default: VP")
    pp.add_argument("--vgs-end", type=float, default=0.0, help="End VGS (V). Default: 0")
    pp.add_argument("--steps", type=int, default=200, help="Number of points")
    pp.add_argument("--out", type=str, default="outputs/transfer_curve.png", help="Output PNG path")
    pp.set_defaults(func=cmd_plot)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
