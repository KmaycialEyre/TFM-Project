"""In-context shift adaptation techniques for TFMs."""

from .bfqc import BalancedFloorQueryCoverConfig, ContextSelection, select_balanced_floor_query_cover
from .domain_markers import (
    DomainMarkerConfig,
    DomainMarkerFrame,
    inject_discrete_domain_markers,
    inject_continuous_domain_shift,
)
from .fallback_router import FallbackRouter, RoutingDecision
from .prior_regularized_attention import regularize_few_shot_predictions
from .ot_alignment import (
    SinkhornTransportResult,
    OTContextSelection,
    compute_sinkhorn_transport,
    OptimalTransportContextSelector,
)
from .soft_prompting import (
    SoftPromptConfig,
    SoftPromptFrame,
    inject_soft_domain_prompt,
)
from .attention_gate import (
    DynamicAttentionGateConfig,
    GatingDecision,
    DynamicAttentionGate,
)

__all__ = [
    "BalancedFloorQueryCoverConfig",
    "ContextSelection",
    "select_balanced_floor_query_cover",
    "DomainMarkerConfig",
    "DomainMarkerFrame",
    "inject_discrete_domain_markers",
    "inject_continuous_domain_shift",
    "regularize_few_shot_predictions",
    "FallbackRouter",
    "RoutingDecision",
    "SinkhornTransportResult",
    "OTContextSelection",
    "compute_sinkhorn_transport",
    "OptimalTransportContextSelector",
    "SoftPromptConfig",
    "SoftPromptFrame",
    "inject_soft_domain_prompt",
    "DynamicAttentionGateConfig",
    "GatingDecision",
    "DynamicAttentionGate",
]
