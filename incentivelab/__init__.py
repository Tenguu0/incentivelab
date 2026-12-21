"""IncentiveLab — anti-gaming simulator for Bittensor subnet incentive design."""
from .engine import PRESETS, SCHEMES, STRATEGIES, SimConfig, compare_schemes, run_simulation

__all__ = ["PRESETS", "SCHEMES", "STRATEGIES", "SimConfig", "compare_schemes", "run_simulation"]
__version__ = "0.1.0"
