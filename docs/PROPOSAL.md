# Proposal — IncentiveLab (Track 2: Tools and Infrastructure)

**2026 Bittensor Global Hackathon · Solo entry · Zulfan Amin Taufiq (Tenguu0)**

## Problem

Every subnet lives or dies by its incentive mechanism, yet designers usually
discover gaming only after launch, when emissions are real: weight-copying,
Sybil UIDs, collusion rings and lazy miners quietly drain honest miners.
Testing a mechanism today means deploying to testnet and hoping attackers show
up. There is no lightweight, local, reproducible way to ask: *"If 35% of my
validators are fooled, how much emission leaks under naive mean vs median vs
commit–reveal?"*

## Solution

**IncentiveLab** is an open-source, fully local anti-gaming simulator for
subnet incentive design:

- Deterministic simulation engine (seeded): honest, lazy, weight-copy, Sybil
  and collusion miner strategies against a configurable validator set.
- Five comparable scoring schemes on the same seeded population: naive mean,
  median, trimmed mean, EMA smoothing, commit–reveal delay.
- Decision metrics: emission **leakage** (attacker share minus fair share for
  true work), attack ROI, Gini, rank correlation between pay and true
  contribution, and the round at which an attack is suppressed.
- One-click presets (Weight-copy attack, Sybil flood, Collusion ring, Lazy
  miners, Mixed attack, Honest baseline), a static web UI with charts and
  JSON/Markdown report export, and a CLI for scripted sweeps.

Example finding (seed 42): Sybil flood leakage falls from **+20.77 pp**
(naive mean) to **+4.11 pp** (median); weight-copy leakage from **+7.16 pp**
to **+1.08 pp** (median) or **+2.27 pp** (commit–reveal).

## Why Track 2

It is a testing framework / performance-evaluation tool for the whole
ecosystem — including Track 1 teams, whose brief explicitly demands resistance
to collusion, Sybil attacks and weight-copying. It runs offline for $0: no
wallet, no keys, no paid inference.

## Status & plan

Working prototype already runs (engine + CLI + web UI + unit tests). Remaining
before submission: public repo + hosted demo, demo video, polish, and a
read-only metagraph-snapshot calibration stretch goal. Target submit-ready
**11 Jan 2027**.

## Honesty box

New code written during the hackathon, AI-assisted. The model is a
design-exploration simplification, documented as such in the README; it makes
no security claims about any live subnet.
