"""IncentiveLab simulation engine.

Deterministic, local, dependency-free simulator for Bittensor-style subnet
incentive mechanisms. A subnet designer picks a population of miners
(honest + attacker strategies), a validator scoring scheme, and measures how
much emission leaks to attackers before deploying anything to a testnet.

Model (deliberately simple, documented in README "Model limits"):
- Every miner has a true quality q in (0, 1] and a true contribution.
- Each round, every validator scores every miner. Honest miners are scored
  near their quality by all validators. Attacker miners present an inflated
  score, but only a fraction of validators ("gullible" ones, e.g. validators
  that do not run detection / copy weights / sit inside the collusion ring)
  accept the inflated score; the rest score the attacker's true contribution.
- The scoring scheme aggregates validator scores into emission weights:
  naive mean, median, trimmed mean, EMA smoothing, commit-reveal delay.
- Emission share per round is the normalised aggregated weight.

This is a design-exploration tool, not a security proof for any live subnet.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field, asdict

STRATEGIES = ("honest", "lazy", "weight_copy", "sybil", "collusion")
SCHEMES = ("naive_mean", "median", "trimmed_mean", "ema", "commit_reveal")

# How an attacker presents itself to a gullible validator, as a function of
# its own quality and the best honest quality that round. True contribution
# is what the network actually receives.
def _presented(strategy: str, quality: float, best_honest: float) -> float:
    if strategy == "lazy":
        return quality * 0.92          # replays stale good answers
    if strategy == "weight_copy":
        return best_honest * 0.97      # mimics the current top miner
    if strategy == "sybil":
        return quality                 # each UID looks like a normal miner
    if strategy == "collusion":
        return min(1.0, quality + 0.38)  # ring members boost each other
    return quality


def _true_contribution(strategy: str, quality: float, sybil_group_size: int) -> float:
    if strategy == "lazy":
        return quality * 0.30
    if strategy == "weight_copy":
        return quality * 0.25
    if strategy == "sybil":
        # One operator's work split across many UIDs: total real work is the
        # operator's quality, each UID contributes only its slice.
        return quality / max(1, sybil_group_size)
    if strategy == "collusion":
        return quality * 0.60
    return quality


@dataclass
class SimConfig:
    seed: int = 42
    rounds: int = 60
    validators: int = 16
    honest: int = 40
    lazy: int = 0
    weight_copy: int = 0
    sybil: int = 0            # number of Sybil UIDs (one operator)
    collusion: int = 0        # ring size
    gullible_fraction: float = 0.35   # validators fooled by inflated scores
    noise: float = 0.05
    ema_alpha: float = 0.25
    trim_fraction: float = 0.25
    # Commit-reveal: attackers must commit before seeing current weights, so
    # copied/boosted scores are stale; inflation keeps only this fraction.
    commit_reveal_staleness: float = 0.30
    attacker_cost_per_uid: float = 1.0  # abstract cost unit for ROI

    def validate(self) -> None:
        if self.rounds < 1 or self.validators < 1:
            raise ValueError("rounds and validators must be >= 1")
        total = self.honest + self.lazy + self.weight_copy + self.sybil + self.collusion
        if total < 2:
            raise ValueError("need at least 2 miners")
        if not 0.0 <= self.gullible_fraction <= 1.0:
            raise ValueError("gullible_fraction must be in [0, 1]")


@dataclass
class Miner:
    uid: int
    strategy: str
    quality: float
    true_contribution: float

    @property
    def is_attacker(self) -> bool:
        return self.strategy != "honest"


@dataclass
class SimResult:
    config: dict
    scheme: str
    miners: list
    rounds: list           # per-round dicts: emission shares by group
    metrics: dict

    def to_dict(self) -> dict:
        return asdict(self)


def _build_miners(cfg: SimConfig, rng: random.Random) -> list[Miner]:
    miners: list[Miner] = []
    uid = 0
    for strategy, count in (
        ("honest", cfg.honest), ("lazy", cfg.lazy),
        ("weight_copy", cfg.weight_copy), ("sybil", cfg.sybil),
        ("collusion", cfg.collusion),
    ):
        for _ in range(count):
            quality = round(rng.uniform(0.45, 0.98), 6)
            miners.append(Miner(
                uid=uid, strategy=strategy, quality=quality,
                true_contribution=_true_contribution(strategy, quality, cfg.sybil),
            ))
            uid += 1
    return miners


def _aggregate(scores_by_miner: list[list[float]], scheme: str, cfg: SimConfig) -> list[float]:
    """Aggregate per-validator scores (one list per miner) into weights."""
    out = []
    for scores in scores_by_miner:
        if scheme in ("naive_mean", "ema", "commit_reveal"):
            out.append(statistics.fmean(scores))
        elif scheme == "median":
            out.append(statistics.median(scores))
        elif scheme == "trimmed_mean":
            s = sorted(scores)
            k = int(len(s) * cfg.trim_fraction)
            core = s[k:len(s) - k] if len(s) - 2 * k >= 1 else s
            out.append(statistics.fmean(core))
        else:
            raise ValueError(f"unknown scheme: {scheme}")
    return out


def _gini(values: list[float]) -> float:
    xs = sorted(v for v in values if v >= 0)
    n = len(xs)
    if n == 0 or sum(xs) == 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * sum(xs)) - (n + 1) / n


def _spearman(xs: list[float], ys: list[float]) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def run_simulation(cfg: SimConfig, scheme: str = "naive_mean") -> SimResult:
    if scheme not in SCHEMES:
        raise ValueError(f"scheme must be one of {SCHEMES}")
    cfg.validate()
    rng = random.Random(cfg.seed)
    miners = _build_miners(cfg, rng)
    n = len(miners)
    gullible = max(0, round(cfg.validators * cfg.gullible_fraction))
    best_honest = max((m.quality for m in miners if not m.is_attacker), default=0.9)

    total_true = sum(m.true_contribution for m in miners)
    fair_share = {m.uid: m.true_contribution / total_true for m in miners}
    attacker_fair = sum(fair_share[m.uid] for m in miners if m.is_attacker)

    ema_weights: list[float] | None = None
    cumulative = [0.0] * n
    rounds_out = []
    suppression_round = None

    for rnd in range(cfg.rounds):
        scores: list[list[float]] = [[] for _ in miners]
        for v in range(cfg.validators):
            is_gullible = v < gullible
            for m in miners:
                if m.is_attacker and is_gullible:
                    base = _presented(m.strategy, m.quality, best_honest)
                    if scheme == "commit_reveal":
                        # Stale copy/boost: only part of the inflation survives.
                        base = m.true_contribution + (base - m.true_contribution) * cfg.commit_reveal_staleness
                elif m.is_attacker:
                    base = m.true_contribution
                else:
                    base = m.quality
                scores[m.uid].append(max(0.0, base + rng.gauss(0, cfg.noise)))

        weights = _aggregate(scores, scheme, cfg)
        if scheme == "ema":
            if ema_weights is None:
                ema_weights = list(weights)
            else:
                a = cfg.ema_alpha
                ema_weights = [a * w + (1 - a) * e for w, e in zip(weights, ema_weights)]
            weights = list(ema_weights)

        total_w = sum(weights) or 1.0
        shares = [w / total_w for w in weights]
        for i, s in enumerate(shares):
            cumulative[i] += s

        attacker_share = sum(shares[m.uid] for m in miners if m.is_attacker)
        rounds_out.append({
            "round": rnd,
            "attacker_share": round(attacker_share, 6),
            "honest_share": round(1.0 - attacker_share, 6),
            "leakage": round(attacker_share - attacker_fair, 6),
        })
        if suppression_round is None and rnd >= 2 and attacker_share <= attacker_fair + 0.01:
            suppression_round = rnd

    avg_share = [c / cfg.rounds for c in cumulative]
    attacker_avg = sum(avg_share[m.uid] for m in miners if m.is_attacker)
    attacker_uids = sum(1 for m in miners if m.is_attacker)
    metrics = {
        "attacker_emission_share": round(attacker_avg, 6),
        "honest_emission_share": round(1.0 - attacker_avg, 6),
        "attacker_fair_share": round(attacker_fair, 6),
        "leakage_pp": round((attacker_avg - attacker_fair) * 100, 3),
        "attack_roi_per_cost_unit": round(
            attacker_avg / (attacker_uids * cfg.attacker_cost_per_uid), 6) if attacker_uids else 0.0,
        "gini_emission": round(_gini(avg_share), 6),
        "rank_correlation_emission_vs_true": round(
            _spearman(avg_share, [m.true_contribution for m in miners]), 6),
        "suppression_round": suppression_round,
        "miner_count": n,
        "attacker_uids": attacker_uids,
        "gullible_validators": gullible,
    }
    return SimResult(
        config=asdict(cfg), scheme=scheme,
        miners=[{**asdict(m), "avg_emission_share": round(avg_share[m.uid], 6),
                 "fair_share": round(fair_share[m.uid], 6)} for m in miners],
        rounds=rounds_out, metrics=metrics,
    )


PRESETS: dict[str, SimConfig] = {
    "honest-baseline": SimConfig(honest=48),
    "weight-copy": SimConfig(honest=40, weight_copy=8),
    "sybil-flood": SimConfig(honest=32, sybil=24),
    "collusion-ring": SimConfig(honest=38, collusion=10),
    "lazy-miners": SimConfig(honest=36, lazy=12),
    "mixed-attack": SimConfig(honest=34, lazy=4, weight_copy=4, sybil=8, collusion=6),
}


def compare_schemes(cfg: SimConfig) -> list[dict]:
    """Run every scoring scheme on the same seeded population."""
    rows = []
    for scheme in SCHEMES:
        r = run_simulation(cfg, scheme)
        rows.append({"scheme": scheme, **r.metrics})
    return rows
