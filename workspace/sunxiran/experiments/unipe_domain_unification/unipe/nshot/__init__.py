"""Round-3 n-shot domain-binding experiment. Does not replace v1/v2 reliability."""

from .backends import BackendIdentity, BackendUnavailable, probe_tabpfn

__all__ = ["BackendIdentity", "BackendUnavailable", "probe_tabpfn"]
