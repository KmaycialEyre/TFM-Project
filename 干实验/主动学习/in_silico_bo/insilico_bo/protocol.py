from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

FORBIDDEN_CELLS = ("DLD1", "dld1", "DLD-1")


@dataclass(frozen=True)
class Protocol:
    version: int
    name: str
    rounds: int
    batch_size: int
    seed_shots: int
    strategies: tuple[str, ...]
    beta: float
    lambda_div: float
    n_estimators: int
    min_samples_leaf: int
    random_state: int
    hit_threshold: float | None
    hit_quantile: float
    forbidden_cells: tuple[str, ...]
    id_column: str
    label_column: str

    @property
    def total_budget(self) -> int:
        return self.rounds * self.batch_size

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> Protocol:
        budget = raw["budget"]
        acq = raw["acquisition"]
        surrogate = raw["surrogate"]
        evaluation = raw["evaluation"]
        leakage = raw["leakage"]
        io = raw["io"]
        forbidden = tuple(str(item) for item in leakage.get("forbidden_cells", FORBIDDEN_CELLS))
        protocol = cls(
            version=int(raw["version"]),
            name=str(raw["name"]),
            rounds=int(budget["rounds"]),
            batch_size=int(budget["batch_size"]),
            seed_shots=int(budget["seed_shots"]),
            strategies=tuple(str(item) for item in raw["strategies"]),
            beta=float(acq["beta"]),
            lambda_div=float(acq["lambda_div"]),
            n_estimators=int(surrogate["n_estimators"]),
            min_samples_leaf=int(surrogate["min_samples_leaf"]),
            random_state=int(surrogate["random_state"]),
            hit_threshold=evaluation.get("hit_threshold"),
            hit_quantile=float(evaluation["hit_quantile"]),
            forbidden_cells=forbidden,
            id_column=str(io["id_column"]),
            label_column=str(io["label_column"]),
        )
        protocol.validate()
        return protocol

    @classmethod
    def load(cls, path: str | Path) -> Protocol:
        with Path(path).open() as handle:
            return cls.from_mapping(yaml.safe_load(handle))

    def validate(self) -> None:
        if self.rounds < 1 or self.batch_size < 1:
            raise ValueError("rounds and batch_size must be positive")
        if self.seed_shots < 0:
            raise ValueError("seed_shots must be non-negative")
        if self.beta < 0 or self.lambda_div < 0:
            raise ValueError("acquisition weights must be non-negative")
        unknown = set(self.strategies) - {"oneshot", "random", "rule", "bo"}
        if unknown:
            raise ValueError(f"unknown strategies: {sorted(unknown)}")


def default_protocol_path() -> Path:
    return (REPOSITORY_ROOT / '干实验/主动学习/in_silico_bo') / "protocol.yaml"
