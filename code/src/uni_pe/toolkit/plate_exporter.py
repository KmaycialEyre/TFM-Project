"""96-well and 384-well microplate layout generator for wet-lab execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd
from .candidate_generator import PegRNACandidate


@dataclass(frozen=True)
class WellAssignment:
    """Designation for a single well."""

    plate_id: str
    well_id: str  # e.g. "A01", "H12"
    row: str
    col: int
    role: Literal["Cheap-Champion", "Active-Exploration", "Diversity-Check", "Control-Blank"]
    candidate_id: str
    pbs_len: int
    rtt_len: int
    notes: str


@dataclass(frozen=True)
class PlateLayout:
    """Complete plate layout specification."""

    plate_id: str
    plate_type: Literal["96-well", "384-well"]
    wells: list[WellAssignment]

    def to_dataframe(self) -> pd.DataFrame:
        records = [
            {
                "Plate": w.plate_id,
                "Well": w.well_id,
                "Row": w.row,
                "Col": w.col,
                "Role": w.role,
                "Candidate_ID": w.candidate_id,
                "PBS_Len": w.pbs_len,
                "RTT_Len": w.rtt_len,
                "Notes": w.notes,
            }
            for w in self.wells
        ]
        return pd.DataFrame(records)


def export_96well_plate(
    selected_candidates: list[PegRNACandidate],
    plate_id: str = "PE_PLATE_01",
    include_controls: bool = True,
) -> PlateLayout:
    """Maps candidates onto standard 96-well plate (A-H, 1-12)."""
    rows = ["A", "B", "C", "D", "E", "F", "G", "H"]
    cols = list(range(1, 13))

    assignments: list[WellAssignment] = []
    cand_idx = 0

    for r in rows:
        for c in cols:
            well_str = f"{r}{c:02d}"

            # Standard negative control wells at H11, H12
            if include_controls and r == "H" and c in (11, 12):
                assignments.append(
                    WellAssignment(
                        plate_id=plate_id,
                        well_id=well_str,
                        row=r,
                        col=c,
                        role="Control-Blank",
                        candidate_id="NTC_CONTROL",
                        pbs_len=0,
                        rtt_len=0,
                        notes="No-pegRNA control",
                    )
                )
                continue

            if cand_idx < len(selected_candidates):
                cand = selected_candidates[cand_idx]
                role = "Cheap-Champion" if cand_idx == 0 else "Active-Exploration"
                assignments.append(
                    WellAssignment(
                        plate_id=plate_id,
                        well_id=well_str,
                        row=r,
                        col=c,
                        role=role,
                        candidate_id=cand.design_id,
                        pbs_len=cand.pbs_len,
                        rtt_len=cand.rtt_len,
                        notes=f"PBS={cand.pbs_seq}; RTT={cand.rtt_seq}",
                    )
                )
                cand_idx += 1
            else:
                assignments.append(
                    WellAssignment(
                        plate_id=plate_id,
                        well_id=well_str,
                        row=r,
                        col=c,
                        role="Control-Blank",
                        candidate_id="EMPTY",
                        pbs_len=0,
                        rtt_len=0,
                        notes="Unused well",
                    )
                )

    return PlateLayout(
        plate_id=plate_id,
        plate_type="96-well",
        wells=assignments,
    )
