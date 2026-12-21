"""IncentiveLab CLI: run a preset or custom scenario, compare scoring schemes."""
from __future__ import annotations

import argparse
import json
import sys

from .engine import PRESETS, SCHEMES, SimConfig, compare_schemes, run_simulation


def _markdown_report(preset: str, rows: list[dict]) -> str:
    lines = [
        f"# IncentiveLab report — preset `{preset}`",
        "",
        "| Scheme | Attacker share | Fair share | Leakage (pp) | Gini | Rank corr. | Suppressed at round |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['scheme']} | {r['attacker_emission_share']:.2%} | "
            f"{r['attacker_fair_share']:.2%} | {r['leakage_pp']:+.2f} | "
            f"{r['gini_emission']:.3f} | {r['rank_correlation_emission_vs_true']:.3f} | "
            f"{r['suppression_round'] if r['suppression_round'] is not None else 'never'} |"
        )
    lines += ["", "_Local deterministic simulation. Not a security guarantee for any live subnet._"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="incentivelab",
                                description="Anti-gaming simulator for Bittensor subnet incentive design")
    p.add_argument("--preset", choices=sorted(PRESETS), default="weight-copy")
    p.add_argument("--scheme", choices=SCHEMES, default="naive_mean")
    p.add_argument("--compare", action="store_true", help="compare all scoring schemes")
    p.add_argument("--seed", type=int)
    p.add_argument("--rounds", type=int)
    p.add_argument("--validators", type=int)
    p.add_argument("--gullible-fraction", type=float)
    p.add_argument("--honest", type=int)
    p.add_argument("--lazy", type=int)
    p.add_argument("--weight-copy", type=int, dest="weight_copy")
    p.add_argument("--sybil", type=int)
    p.add_argument("--collusion", type=int)
    p.add_argument("--format", choices=("table", "json", "markdown"), default="table")
    args = p.parse_args(argv)

    cfg = SimConfig(**vars(PRESETS[args.preset]))
    for key in ("seed", "rounds", "validators", "gullible_fraction",
                "honest", "lazy", "weight_copy", "sybil", "collusion"):
        val = getattr(args, key)
        if val is not None:
            setattr(cfg, key, val)

    if args.compare:
        rows = compare_schemes(cfg)
        if args.format == "json":
            print(json.dumps({"preset": args.preset, "config": vars(cfg), "schemes": rows}, indent=2))
        elif args.format == "markdown":
            print(_markdown_report(args.preset, rows))
        else:
            print(f"Preset: {args.preset}  (seed={cfg.seed}, rounds={cfg.rounds}, validators={cfg.validators})")
            print(f"{'scheme':<16}{'attacker':>10}{'fair':>9}{'leak pp':>10}{'gini':>8}{'rank r':>9}  suppressed")
            for r in rows:
                sup = r["suppression_round"] if r["suppression_round"] is not None else "never"
                print(f"{r['scheme']:<16}{r['attacker_emission_share']:>10.2%}"
                      f"{r['attacker_fair_share']:>9.2%}{r['leakage_pp']:>+10.2f}"
                      f"{r['gini_emission']:>8.3f}{r['rank_correlation_emission_vs_true']:>9.3f}  {sup}")
        return 0

    result = run_simulation(cfg, args.scheme)
    if args.format == "json":
        print(json.dumps(result.to_dict(), indent=2))
    elif args.format == "markdown":
        print(_markdown_report(args.preset, [{"scheme": args.scheme, **result.metrics}]))
    else:
        m = result.metrics
        print(f"Preset {args.preset} / scheme {args.scheme}")
        for k, v in m.items():
            print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
