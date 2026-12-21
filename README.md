# IncentiveLab — Anti-Gaming Simulator for Bittensor Subnets

Test your subnet incentive mechanism against **weight-copying, Sybil floods,
collusion rings and lazy miners** — locally and deterministically, before you
deploy anything to testnet. IncentiveLab measures how much emission leaks to
attackers under each validator scoring scheme, so a subnet designer can pick
(and defend) a mechanism with numbers instead of intuition.

Built for the **2026 Bittensor Global Hackathon, Track 2 (Tools and
Infrastructure)** — testing frameworks / performance evaluation. New code
written during the hackathon, AI-assisted. No wallet, no keys, no chain
transactions, no paid APIs: everything runs offline for $0.

> **Status (Checkpoint #2):** local simulator MVP complete (engine, CLI,
> web UI, 8/8 tests). There is **no live Bittensor integration yet** — no
> metagraph import, no chain reads. Read-only public metagraph calibration
> is planned before the final submission (see Roadmap).

![IncentiveLab web UI](docs/preview-ui.png)

## Quick start

Requirements: Python 3.10+ (standard library only). No install needed.

```bash
# Compare every scoring scheme against a weight-copy attack
python3 -m incentivelab --preset weight-copy --compare

# Sybil flood, Markdown report you can paste into a subnet proposal
python3 -m incentivelab --preset sybil-flood --compare --format markdown

# Custom scenario
python3 -m incentivelab --preset mixed-attack --scheme median \
    --validators 32 --gullible-fraction 0.25 --rounds 120 --format json
```

Web UI (static, no backend): open `web/index.html` in a browser, or serve it:

```bash
python3 -m http.server -d web 8000   # then http://localhost:8000
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## What it models

- **Miners** with true quality and true contribution, in five strategies:
  `honest`, `lazy` (replays stale answers), `weight_copy` (mimics the current
  top miner), `sybil` (one operator, many UIDs, work split across them),
  `collusion` (ring members boost each other's scores).
- **Validators**: a configurable fraction are "gullible" — they accept an
  attacker's inflated presented score (no detection, copied weights, or
  sitting inside the ring). The rest score true contribution.
- **Scoring schemes** to compare on the *same seeded population*:
  `naive_mean`, `median`, `trimmed_mean`, `ema` smoothing, and
  `commit_reveal` (attackers commit before seeing current weights, so copied
  scores go stale).
- **Presets**: `honest-baseline`, `weight-copy`, `sybil-flood`,
  `collusion-ring`, `lazy-miners`, `mixed-attack`.

## Metrics

| Metric | Meaning |
|---|---|
| Attacker emission share | % of emission attackers actually receive |
| Fair share | % attackers would get for their true contribution |
| **Leakage (pp)** | Attacker share − fair share: emission stolen from honest miners |
| Attack ROI | Emission share per attacker UID cost unit |
| Gini | Emission concentration across miners |
| Rank correlation | Spearman(emission, true contribution) — does pay track work? |
| Suppression round | First round attacker share falls to ≈ fair share |

Example (seed 42, defaults): a Sybil flood leaks **+20.77 pp** under naive
mean, **+4.11 pp** under median aggregation; a weight-copy attack leaks
**+7.16 pp** under naive mean, **+1.08 pp** under median, **+2.27 pp** under
commit–reveal. Reproduce with the commands above.

## Model limits (read this)

IncentiveLab is a **design-exploration tool, not a security proof**. The model
is deliberately simple: presented scores, gullible-validator fraction and true
contributions are parameters, not measurements of any live subnet; there is no
stake weighting, no deregistration, no immunity period, no real task
distribution. Use it to compare mechanisms and find fragile parameter regions,
then validate on testnet. Simulation results are not a guarantee about
mainnet behaviour.

## Roadmap

- Import a public metagraph snapshot (read-only) to calibrate miner/validator
  counts and stake distribution.
- Lazy-validator preset (validators copying other validators' weights).
- Stake-weighted aggregation and deregistration dynamics.

## License

MIT — see `LICENSE`.
