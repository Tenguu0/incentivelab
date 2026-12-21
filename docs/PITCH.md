# Pitch — IncentiveLab

**One line:** Crash-test your subnet's incentive mechanism against
weight-copying, Sybil, collusion and lazy miners — locally, before emissions
are real.

## Problem
Subnet designers pick scoring mechanisms by intuition, then learn about gaming
on mainnet, where leakage is paid in real emissions and honest miners leave.

## Product
Open-source deterministic simulator (Python engine + CLI + static web UI):
five attacker strategies, five validator scoring schemes compared on the same
seeded population, leakage/ROI/Gini/rank-correlation metrics, one-click attack
presets, exportable JSON/Markdown reports for subnet proposals.

## Users
New subnet teams (including this hackathon's Track 1 builders), existing
subnet owners tuning mechanisms, validators evaluating scoring changes, and
researchers teaching incentive design.

## Go-to-market
1. Free open-source release + hosted demo; share preset findings (e.g. "median
   cuts Sybil leakage 5×") in Bittensor community channels.
2. Adoption via subnet proposal templates: attach an IncentiveLab report as
   evidence of anti-gaming design.
3. Revenue path: paid incentive-audit engagements and custom attack modelling
   for subnet teams pre-launch; hosted sweep service for large parameter grids.

## Roadmap
Read-only metagraph snapshot calibration → stake-weighted aggregation +
deregistration dynamics → lazy-validator attacks → hosted parameter sweeps.

## Ask
Track 2 recognition and feedback from subnet judges; the tool is free for the
ecosystem either way.
