"""Phase 1 experiment definitions: which neurons get Poisson input, on which connectome.

Every neuron list cites where it came from. Add experiments here, never inline
in a run script, so each saved result can be traced back to its definition.
"""
from __future__ import annotations

# 21 sugar-sensing gustatory receptor neurons (right hemisphere), v630 root IDs.
# Source: Shiu et al. repo, example.ipynb cell 3 (commit 91bdd1e).
SUGAR_V630 = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]

# MN9 proboscis motor neuron. Source: example.ipynb cell 17 (same ID in v630 and v783).
MN9 = 720575940660219265

EXPERIMENTS: dict[str, dict] = {
    # Phase 1 step 1: Shiu's own example, exactly as written (150 Hz, 30 trials, v630).
    "sugarR_v630": {
        "connectome": "630",
        "exc": SUGAR_V630,
        "source": "Shiu et al. repo example.ipynb cells 3 and 7",
    },
    # The repo's results/example/sugarR.parquet turned out to match a 200 Hz run,
    # not 150 Hz (see results/phase1/v630_check.md). These two runs compare
    # neuron by neuron against the saved files at the rates they were made with.
    "sugarR_v630_200Hz": {
        "connectome": "630",
        "exc": SUGAR_V630,
        "params": {"r_poi": ("Hz", 200)},
        "base_seed": 2000,
        "source": "check against results/example/sugarR.parquet",
    },
    "sugarR_v630_100Hz": {
        "connectome": "630",
        "exc": SUGAR_V630,
        "params": {"r_poi": ("Hz", 100)},
        "base_seed": 3000,
        "source": "check against results/example/sugarR_100Hz.parquet (example.ipynb cell 13)",
    },
}


def build_params(default_params: dict, overrides: dict) -> dict:
    """Copy Shiu's default_params and apply overrides.

    Overrides are (unit_name, value) pairs, e.g. {"r_poi": ("Hz", 200)}, so the
    experiment table stays plain data. The copy matters: Shiu's notebook edits
    default_params in place, the likely way one of his saved files ended up
    at 200 Hz.
    """
    import brian2
    p = dict(default_params)
    for k, (unit, val) in overrides.items():
        p[k] = val * getattr(brian2, unit)
    return p
