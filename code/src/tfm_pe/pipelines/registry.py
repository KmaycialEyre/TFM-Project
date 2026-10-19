"""Stable name-based construction for reusable pipelines."""

from __future__ import annotations

from typing import Any

from tfm_pe.modules.tfm_backends import ModelFactory

from tfm_pe.pipelines.tl_andi import TLANDIConfig, TLANDIPipeline


def create_pipeline(name: str, *, model_factory: ModelFactory, config: Any) -> TLANDIPipeline:
    normalized = name.strip().lower().replace("-", "_")
    if normalized != "tl_andi":
        raise ValueError("unknown pipeline; available pipeline: tl_andi")
    if isinstance(config, dict):
        config = TLANDIConfig.from_dict(config)
    if not isinstance(config, TLANDIConfig):
        raise TypeError("tl_andi config must be a TLANDIConfig or a dictionary")
    return TLANDIPipeline(model_factory=model_factory, config=config)
