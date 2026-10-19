"""Model-Free pegRNA candidate enumeration for target genomic loci."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class PegRNACandidate:
    """A generated pegRNA candidate design."""

    design_id: str
    target_locus_id: str
    spacer_seq: str
    pbs_seq: str
    rtt_seq: str
    pbs_len: int
    rtt_len: int
    gc_pbs: float
    gc_rtt: float
    poly_t_terminated: bool


def _complement(seq: str) -> str:
    trans = str.maketrans("ATCGNatcgn", "TAGCNtagcn")
    return seq.translate(trans)


def _reverse_complement(seq: str) -> str:
    return _complement(seq)[::-1]


def _gc_content(seq: str) -> float:
    if not seq:
        return 0.0
    gc_count = sum(1 for b in seq.upper() if b in "GC")
    return float(gc_count / len(seq))


def generate_pegRNA_candidates(
    target_dna: str,
    nick_pos: int,
    edit_seq: str,
    pbs_len_range: tuple[int, int] = (10, 16),
    rtt_len_range: tuple[int, int] = (10, 22),
    target_locus_id: str = "locus_demo",
) -> list[PegRNACandidate]:
    """Generates all combinations of PBS and RTT lengths tiling the nick position.
    
    nick_pos: 0-indexed position in target_dna where Cas9 nicks the non-target strand.
    """
    candidates: list[PegRNACandidate] = []

    # Spacer: 20nt upstream of nick
    spacer_start = max(0, nick_pos - 17)
    spacer_seq = target_dna[spacer_start : nick_pos + 3]

    for pbs_len in range(pbs_len_range[0], pbs_len_range[1] + 1):
        # PBS binds to the non-target strand upstream of nick: reverse complement
        pbs_start = nick_pos - pbs_len
        if pbs_start < 0:
            continue
        pbs_template = target_dna[pbs_start:nick_pos]
        pbs_seq = _reverse_complement(pbs_template)

        for rtt_len in range(rtt_len_range[0], rtt_len_range[1] + 1):
            # RTT contains edit sequence and homologous downstream sequence
            rtt_raw = edit_seq + target_dna[nick_pos : nick_pos + rtt_len - len(edit_seq)]
            rtt_seq = _reverse_complement(rtt_raw) if len(rtt_raw) >= rtt_len else rtt_raw

            has_poly_t = "TTTT" in (pbs_seq + rtt_seq).upper()

            uid_str = f"{target_locus_id}::{spacer_seq}::{pbs_seq}::{rtt_seq}"
            design_id = hashlib.sha256(uid_str.encode()).hexdigest()[:16]

            candidates.append(
                PegRNACandidate(
                    design_id=design_id,
                    target_locus_id=target_locus_id,
                    spacer_seq=spacer_seq,
                    pbs_seq=pbs_seq,
                    rtt_seq=rtt_seq,
                    pbs_len=pbs_len,
                    rtt_len=rtt_len,
                    gc_pbs=_gc_content(pbs_seq),
                    gc_rtt=_gc_content(rtt_seq),
                    poly_t_terminated=has_poly_t,
                )
            )

    return candidates
