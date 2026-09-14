from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ContextQuota:
    k_shots: int
    n_source: int
    n_floor: int | None
    n_query_nn: int | None
    n_joint_anchors: int | None
    total: int
    curve: str

    def as_dict(self) -> dict[str, int | str | None]:
        return asdict(self)


def cross_literature_quota(k: int, total: int = 1000) -> ContextQuota:
    """Exact copy of the cross-literature formula. Requires k < B."""

    if not 0 <= k < total:
        raise ValueError("Shots must be smaller than the context budget")
    if k == 0:
        floor = int(total * 0.3)
        return ContextQuota(0, total, floor, total - floor, 0, total, "cross_literature_B1000")
    remaining = total - k
    floor = min(remaining, max(0, int(total * 0.25) - k // 4))
    query = min(remaining - floor, max(0, int(total * 0.56) - k // 2))
    joint = remaining - floor - query
    return ContextQuota(k, remaining, floor, query, joint, total, "cross_literature_B1000")


def growing_budget(*, n_source: int, k: int) -> ContextQuota:
    if k < 0 or n_source < 1:
        raise ValueError("invalid growing budget")
    return ContextQuota(k, n_source, None, None, None, n_source + k, "growing")


def fixed_total_budget(*, total: int, k: int) -> ContextQuota:
    if not 0 <= k < total:
        raise ValueError("fixed-B curve requires k < B so source slots remain")
    return ContextQuota(k, total - k, None, None, None, total, "fixed_B")
