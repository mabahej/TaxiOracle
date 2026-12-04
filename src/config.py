"""Experiment profiles, explicitly time ordered to prevent look-ahead."""
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / 'data'
RAW_DIR = DATA_DIR / 'raw'
REF_DIR = DATA_DIR / 'reference'
OUT_DIR = PROJECT_ROOT / 'outputs'

@dataclass(frozen=True)
class Profile:
    name: str
    months: tuple[str, ...]
    training_end: str    # exclusive; validation starts here
    validation_end: str  # exclusive; test starts here
    data_end: str        # exclusive; test ends here
    top_zones: int
    trees: int
    gbt_iters: int

QUICK = Profile(
    name='quick',
    months=tuple(f'2024-{m:02d}' for m in range(1, 7)),
    training_end='2024-05-01', validation_end='2024-06-01',
    data_end='2024-07-01', top_zones=45, trees=28, gbt_iters=18,
)
FULL = Profile(
    name='full',
    months=tuple([f'2024-{m:02d}' for m in range(1, 13)] +
                 [f'2025-{m:02d}' for m in range(1, 4)]),
    training_end='2024-11-01', validation_end='2025-01-01',
    data_end='2025-04-01', top_zones=100, trees=55, gbt_iters=32,
)
PROFILES = {'quick': QUICK, 'full': FULL}
