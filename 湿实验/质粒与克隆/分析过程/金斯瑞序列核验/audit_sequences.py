#!/usr/bin/env python3
"""Exact sequence audit for GenScript order C6362221G0.

Uses only the Python standard library so the audit is reproducible in the
workspace without external parsers. SnapGene's DNA packet is read directly
from the documented packet framing (1-byte type, 4-byte big-endian length).
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
WET_LAB = ROOT / "workspace" / "wangheyi" / "湿实验"
GENESCRIPT = WET_LAB / "03_质粒与克隆" / "金斯瑞订单_C6362221G0"
SELECTED_JSON = WET_LAB / "01_引导RNA设计" / "分析过程" / "selected_tfm_gradient16.json"
OUT_JSON = Path(__file__).with_name("sequence_audit.json")
FINAL_WORKBOOK = (
    WET_LAB
    / "01_引导RNA设计"
    / "交付文件"
    / "最终16条梯度方案_20260823"
    / "TFM_HeLa_PE2_final_pegRNA_gradient16.xlsx"
)


def normalize_sequence(text: str) -> str:
    return "".join(re.findall(r"[ACGTNacgtn]", text)).upper()


def sha256(sequence: str) -> str:
    return hashlib.sha256(sequence.encode("ascii")).hexdigest()


def reverse_complement(sequence: str) -> str:
    return sequence.translate(str.maketrans("ACGTN", "TGCAN"))[::-1]


def read_snapgene(path: Path) -> dict:
    data = path.read_bytes()
    pos = 0
    packets = []
    dna_payloads = []
    while pos + 5 <= len(data):
        packet_type = data[pos]
        packet_length = int.from_bytes(data[pos + 1 : pos + 5], "big")
        start = pos + 5
        end = start + packet_length
        if end > len(data):
            raise ValueError(f"Truncated SnapGene packet in {path}: {packet_type=}, {packet_length=}")
        payload = data[start:end]
        packets.append({"type": packet_type, "length": packet_length})
        if packet_type == 0:
            if not payload:
                raise ValueError(f"Empty DNA packet in {path}")
            flags = payload[0]
            sequence = payload[1:].decode("ascii").upper()
            if not re.fullmatch(r"[ACGTN]+", sequence):
                raise ValueError(f"Non-DNA characters in SnapGene DNA packet: {path}")
            dna_payloads.append((flags, sequence))
        pos = end
    if pos != len(data):
        raise ValueError(f"Trailing bytes in SnapGene file {path}: {len(data) - pos}")
    if len(dna_payloads) != 1:
        raise ValueError(f"Expected one DNA packet in {path}, found {len(dna_payloads)}")
    flags, sequence = dna_payloads[0]
    return {
        "path": str(path),
        "length": len(sequence),
        "sha256": sha256(sequence),
        "dna_flags": flags,
        "packet_count": len(packets),
        "packet_types": [p["type"] for p in packets],
        "sequence": sequence,
    }


def circular_relation(reference: str, query: str) -> dict:
    if len(reference) != len(query):
        return {"equal": False, "reason": "length_mismatch", "reference_length": len(reference), "query_length": len(query)}
    doubled = reference + reference
    offset = doubled.find(query)
    if 0 <= offset < len(reference):
        return {"equal": True, "orientation": "same", "rotation_offset": offset}
    query_rc = reverse_complement(query)
    offset = doubled.find(query_rc)
    if 0 <= offset < len(reference):
        return {"equal": True, "orientation": "reverse_complement", "rotation_offset": offset}
    mismatches_linear = sum(a != b for a, b in zip(reference, query))
    return {"equal": False, "reason": "sequence_mismatch", "linear_mismatches": mismatches_linear}


def rotate_to_motif(sequence: str, motif: str) -> tuple[str, int]:
    pos = sequence.find(motif)
    if pos < 0:
        raise ValueError(f"Motif not found: {motif}")
    if sequence.find(motif, pos + 1) >= 0:
        raise ValueError(f"Motif not unique: {motif}")
    return sequence[pos:] + sequence[:pos], pos


def orient_and_rotate_to_motif(sequence: str, motif: str) -> tuple[str, str, int]:
    if motif in sequence:
        rotated, pos = rotate_to_motif(sequence, motif)
        return rotated, "same", pos
    sequence_rc = reverse_complement(sequence)
    if motif in sequence_rc:
        rotated, pos = rotate_to_motif(sequence_rc, motif)
        return rotated, "reverse_complement", pos
    raise ValueError(f"Motif not found in either orientation: {motif}")


def read_fasta(path: Path) -> dict[str, str]:
    records: dict[str, str] = {}
    name = None
    chunks: list[str] = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if name is not None:
                records[name] = normalize_sequence("".join(chunks))
            name = line[1:].strip()
            chunks = []
        else:
            chunks.append(line)
    if name is not None:
        records[name] = normalize_sequence("".join(chunks))
    return records


def read_genbank(path: Path) -> dict:
    text = path.read_text(encoding="ascii")
    locus = re.search(r"^LOCUS\s+(\S+)\s+(\d+) bp", text, re.MULTILINE)
    definition = re.search(r"^DEFINITION\s+(.+)$", text, re.MULTILINE)
    origin = re.search(r"^ORIGIN\s*\n(.*?)^//", text, re.MULTILINE | re.DOTALL)
    feature = re.search(r"misc_feature\s+(\d+)\.\.(\d+)\s*\n\s+/note=\"Insert Sequence\"", text)
    if not (locus and definition and origin and feature):
        raise ValueError(f"Could not parse required GenBank fields in {path}")
    sequence = normalize_sequence(origin.group(1))
    expected_length = int(locus.group(2))
    if len(sequence) != expected_length:
        raise ValueError(f"GenBank length mismatch in {path}: LOCUS {expected_length}, sequence {len(sequence)}")
    start, end = map(int, feature.groups())
    return {
        "path": str(path),
        "locus": locus.group(1),
        "definition": definition.group(1).strip(),
        "length": len(sequence),
        "sha256": sha256(sequence),
        "insert_feature_start": start,
        "insert_feature_end": end,
        "insert_feature_sequence": sequence[start - 1 : end],
        "sequence": sequence,
    }


def parse_order(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    gene_records = {}
    for match in re.finditer(
        r"Gene name:\s*([^\n]+)\n.*?Length:(\d+)bp\s*\n\s*\nSequence:\s*\n(.*?)\n\s*\nDelivery Time:",
        text,
        re.DOTALL,
    ):
        name = match.group(1).strip()
        declared_length = int(match.group(2))
        sequence = normalize_sequence(match.group(3))
        gene_records[name] = {
            "declared_length": declared_length,
            "length": len(sequence),
            "length_matches": declared_length == len(sequence),
            "sha256": sha256(sequence),
            "sequence": sequence,
        }
    vector_sequences = []
    for match in re.finditer(
        r"Vector sequence\(Full\):\s*\n(.*?)(?=\n\s*\n(?:Delivery form:|Additional requirements:))",
        text,
        re.DOTALL,
    ):
        sequence = normalize_sequence(match.group(1))
        vector_sequences.append(sequence)
    return {"gene_records": gene_records, "vector_sequences": vector_sequences}


def read_xlsx_sheet_cells(path: Path, sheet_name: str) -> dict[str, str]:
    """Read displayed raw cell values from an XLSX sheet using OOXML only."""
    main_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg_rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    with zipfile.ZipFile(path) as archive:
        workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
        rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_targets = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in rels_root.findall(f"{{{pkg_rel_ns}}}Relationship")
        }
        sheet_rel_id = None
        for sheet in workbook_root.findall(f".//{{{main_ns}}}sheet"):
            if sheet.attrib.get("name") == sheet_name:
                sheet_rel_id = sheet.attrib[f"{{{rel_ns}}}id"]
                break
        if sheet_rel_id is None:
            raise KeyError(f"Sheet not found in {path}: {sheet_name}")
        target = rel_targets[sheet_rel_id]
        sheet_path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"

        shared_strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for si in shared_root.findall(f"{{{main_ns}}}si"):
                shared_strings.append("".join(node.text or "" for node in si.iter(f"{{{main_ns}}}t")))

        sheet_root = ET.fromstring(archive.read(sheet_path))
        cells = {}
        for cell in sheet_root.findall(f".//{{{main_ns}}}c"):
            address = cell.attrib.get("r")
            cell_type = cell.attrib.get("t")
            value_node = cell.find(f"{{{main_ns}}}v")
            if cell_type == "inlineStr":
                value = "".join(node.text or "" for node in cell.iter(f"{{{main_ns}}}t"))
            elif value_node is None:
                value = ""
            elif cell_type == "s":
                value = shared_strings[int(value_node.text)]
            else:
                value = value_node.text or ""
            cells[address] = value
        return cells


def common_prefix_length(a: str, b: str) -> int:
    limit = min(len(a), len(b))
    i = 0
    while i < limit and a[i] == b[i]:
        i += 1
    return i


def common_suffix_length(a: str, b: str, prefix_limit: int = 0) -> int:
    limit = min(len(a), len(b)) - prefix_limit
    i = 0
    while i < limit and a[-1 - i] == b[-1 - i]:
        i += 1
    return i


def bsai_site_count(sequence: str) -> int:
    return sequence.count("GGTCTC") + sequence.count("GAGACC")


def main() -> None:
    addgene_132775 = read_snapgene(GENESCRIPT / "Addgene序列" / "addgene-plasmid-132775-sequence-259720.dna")
    addgene_132777 = read_snapgene(GENESCRIPT / "Addgene序列" / "addgene-plasmid-132777-sequence-364379.dna")
    sent_pe2 = read_snapgene(GENESCRIPT / "实际发送的质粒" / "pCMV-PE2.dna")
    sent_peg_acceptor = read_snapgene(GENESCRIPT / "实际发送的质粒" / "pU6-pegRNA-GG-acceptor.dna")

    submitted_plasmid_checks = {
        "pCMV-PE2_vs_Addgene_132775": circular_relation(addgene_132775["sequence"], sent_pe2["sequence"]),
        "pU6-pegRNA-GG-acceptor_vs_Addgene_132777": circular_relation(
            addgene_132777["sequence"], sent_peg_acceptor["sequence"]
        ),
    }

    order = parse_order(GENESCRIPT / "Order-C6362221G0.txt")
    fasta = read_fasta(GENESCRIPT / "Fasta_Final C6362221G0.txt")
    genbanks = {}
    for path in sorted((GENESCRIPT / "质粒序列_GB格式").glob("*.gb")):
        record = read_genbank(path)
        genbanks[record["definition"]] = record

    selected = json.loads(SELECTED_JSON.read_text(encoding="utf-8"))
    workbook_cells = read_xlsx_sheet_cells(FINAL_WORKBOOK, "克隆与全长序列")
    workbook_pegrnas = {}
    for row in range(5, 21):
        panel_id = workbook_cells.get(f"A{row}")
        pegrna = workbook_cells.get(f"L{row}")
        if panel_id and pegrna:
            workbook_pegrnas[panel_id] = pegrna
    counters = defaultdict(int)
    expected = {}
    for record in selected["selected_records"]:
        locus = record["locus"]
        counters[locus] += 1
        name = f"{locus}-{counters[locus]}"
        expected[name] = {
            "locus": locus,
            "gradient_level": record["gradient_level"],
            "rank": record["rank"],
            "predicted_efficiency": record["predicted_efficiency"],
            "design_id": record["design_id"],
            "spacer": record["spacer"],
            "scaffold": record["scaffold"],
            "extension": record["extension"],
            "pegrna": record["pegrna"],
            "pbs": record["pbs"],
            "rtt": record["rtt"],
        }

    reference_start = "GGTGCTACAGAGTTCTTGAAGTGGTGGCCTAA"
    ref_rotated, ref_orientation, ref_rotation = orient_and_rotate_to_motif(
        addgene_132777["sequence"], reference_start
    )
    reverse_bsai_positions = [i for i in range(len(ref_rotated)) if ref_rotated.startswith("GAGACC", i)]
    forward_bsai_positions = [i for i in range(len(ref_rotated)) if ref_rotated.startswith("GGTCTC", i)]
    if len(reverse_bsai_positions) != 1 or len(forward_bsai_positions) != 1:
        raise ValueError(
            f"Expected one BsaI site in each orientation, found {reverse_bsai_positions=} {forward_bsai_positions=}"
        )
    # BsaI cuts outside its recognition sequence. In this Addgene orientation,
    # the replaceable 821-bp cassette runs from the base immediately before the
    # reverse BsaI site through the base immediately after the forward site.
    fixed_cut_start = reverse_bsai_positions[0] - 1
    fixed_cut_end = forward_bsai_positions[0] + len("GGTCTC") + 1
    if fixed_cut_end - fixed_cut_start != 821:
        raise ValueError(
            f"Unexpected exchangeable cassette length: {fixed_cut_end - fixed_cut_start}"
        )
    order_vector_checks = []
    for idx, sequence in enumerate(order["vector_sequences"], start=1):
        order_vector_checks.append(
            {
                "index": idx,
                "length": len(sequence),
                "sha256": sha256(sequence),
                "vs_Addgene_132777": circular_relation(addgene_132777["sequence"], sequence),
                "vs_actual_sent_pU6": circular_relation(sent_peg_acceptor["sequence"], sequence),
            }
        )

    expected_sequence_to_name = {value["pegrna"]: name for name, value in expected.items()}
    construct_checks = []
    cut_boundaries = set()
    for expected_name, exp in expected.items():
        level_code = {"高": "H", "中高": "MH", "中低": "ML", "低": "L"}[exp["gradient_level"]]
        panel_id = f"{exp['locus']}-{level_code}"
        final_name = f"{expected_name}_Addgene #132777"
        order_gene = order["gene_records"].get(expected_name)
        gb = genbanks.get(final_name)
        fasta_key = next((key for key in fasta if key.endswith(final_name)), None)
        fasta_sequence = fasta.get(fasta_key) if fasta_key else None
        if order_gene is None or gb is None or fasta_sequence is None:
            construct_checks.append(
                {
                    "name": expected_name,
                    "final_name": final_name,
                    "missing": {
                        "order_gene": order_gene is None,
                        "genbank": gb is None,
                        "fasta": fasta_sequence is None,
                    },
                }
            )
            continue

        final_sequence = gb["sequence"]
        if not final_sequence.startswith(reference_start):
            final_sequence, final_orientation, final_rotation = orient_and_rotate_to_motif(
                final_sequence, reference_start
            )
        else:
            final_orientation = "same"
            final_rotation = 0
        maximal_common_prefix = common_prefix_length(ref_rotated, final_sequence)
        maximal_common_suffix = common_suffix_length(ref_rotated, final_sequence, maximal_common_prefix)
        suffix_length = len(ref_rotated) - fixed_cut_end
        removed = ref_rotated[fixed_cut_start:fixed_cut_end]
        inserted = final_sequence[fixed_cut_start : len(final_sequence) - suffix_length]
        cut_boundaries.add((fixed_cut_start, fixed_cut_end, len(removed)))
        reconstructed = ref_rotated[:fixed_cut_start] + exp["pegrna"] + ref_rotated[fixed_cut_end:]

        order_match_name = expected_sequence_to_name.get(order_gene["sequence"])
        gb_insert_match_name = expected_sequence_to_name.get(gb["insert_feature_sequence"])
        downstream = final_sequence[fixed_cut_start + len(inserted) : fixed_cut_start + len(inserted) + 20]
        upstream = final_sequence[max(0, fixed_cut_start - 20) : fixed_cut_start]
        terminator_t_run = len(downstream) - len(downstream.lstrip("T"))

        construct_checks.append(
            {
                "name": expected_name,
                "final_name": final_name,
                "gradient_level": exp["gradient_level"],
                "rank": exp["rank"],
                "predicted_efficiency": exp["predicted_efficiency"],
                "design_id": exp["design_id"],
                "workbook_panel_id": panel_id,
                "workbook_insert_exact_expected": workbook_pegrnas.get(panel_id) == exp["pegrna"],
                "expected_insert_length": len(exp["pegrna"]),
                "order_declared_length": order_gene["declared_length"],
                "order_actual_length": order_gene["length"],
                "order_length_matches": order_gene["length_matches"],
                "order_insert_exact_expected": order_gene["sequence"] == exp["pegrna"],
                "order_sequence_matches_expected_name": order_match_name,
                "gb_length": gb["length"],
                "gb_insert_feature_length": len(gb["insert_feature_sequence"]),
                "gb_insert_feature_exact_expected": gb["insert_feature_sequence"] == exp["pegrna"],
                "gb_insert_matches_expected_name": gb_insert_match_name,
                "gb_exact_fasta": gb["sequence"] == fasta_sequence,
                "gb_exact_order_full_fasta": gb["sequence"] == fasta_sequence,
                "gb_exact_expected_construct": final_sequence == reconstructed,
                "final_rotation_to_reference_start": final_rotation,
                "final_orientation_to_reference_start": final_orientation,
                "maximal_common_prefix_length": maximal_common_prefix,
                "maximal_common_suffix_length": maximal_common_suffix,
                "backbone_prefix_length": fixed_cut_start,
                "backbone_removed_start_1based": fixed_cut_start + 1,
                "backbone_removed_end_1based": fixed_cut_end,
                "backbone_removed_length": len(removed),
                "replacement_insert_length": len(inserted),
                "replacement_insert_exact_expected": inserted == exp["pegrna"],
                "feature_coordinates_match_replacement": (
                    gb["insert_feature_start"] == fixed_cut_start + 1
                    and gb["insert_feature_end"] == fixed_cut_start + len(exp["pegrna"])
                ),
                "upstream_20": upstream,
                "downstream_20": downstream,
                "downstream_initial_T_run": terminator_t_run,
                "spacer_exact_5prime": inserted.startswith(exp["spacer"]),
                "architecture_exact": inserted == exp["spacer"] + exp["scaffold"] + exp["extension"],
                "insert_starts_G": inserted.startswith("G"),
                "insert_internal_polyT4": "TTTT" in inserted,
                "insert_internal_BsaI": bsai_site_count(inserted),
                "final_construct_BsaI_sites": bsai_site_count(final_sequence),
                "reference_removed_BsaI_sites": bsai_site_count(removed),
                "final_sha256": gb["sha256"],
                "insert_sha256": sha256(inserted),
            }
        )

    check_fields = [
        "order_length_matches",
        "order_insert_exact_expected",
        "gb_insert_feature_exact_expected",
        "gb_exact_fasta",
        "gb_exact_expected_construct",
        "replacement_insert_exact_expected",
        "feature_coordinates_match_replacement",
        "spacer_exact_5prime",
        "architecture_exact",
        "insert_starts_G",
        "workbook_insert_exact_expected",
    ]
    passed_constructs = sum(
        all(record.get(field) is True for field in check_fields)
        and record.get("insert_internal_polyT4") is False
        and record.get("insert_internal_BsaI") == 0
        for record in construct_checks
    )

    report = {
        "audit_scope": "C6362221G0: actual submitted plasmids, Addgene references, order sequences, 16 final GenBank/FASTA constructs, and selected TFM panel",
        "reference_files": {
            "Addgene_132775": {key: value for key, value in addgene_132775.items() if key != "sequence"},
            "Addgene_132777": {key: value for key, value in addgene_132777.items() if key != "sequence"},
            "actual_sent_pCMV_PE2": {key: value for key, value in sent_pe2.items() if key != "sequence"},
            "actual_sent_pU6_acceptor": {key: value for key, value in sent_peg_acceptor.items() if key != "sequence"},
        },
        "submitted_plasmid_checks": submitted_plasmid_checks,
        "reference_orientation_to_order_orientation": ref_orientation,
        "reference_rotation_to_order_orientation": ref_rotation,
        "reference_BsaI_site_count": bsai_site_count(ref_rotated),
        "order_gene_record_count": len(order["gene_records"]),
        "order_vector_sequence_count": len(order["vector_sequences"]),
        "fasta_record_count": len(fasta),
        "genbank_record_count": len(genbanks),
        "expected_record_count": len(expected),
        "workbook_pegrna_record_count": len(workbook_pegrnas),
        "order_vector_checks": order_vector_checks,
        "construct_cut_boundaries": sorted(cut_boundaries),
        "construct_checks": construct_checks,
        "summary": {
            "submitted_plasmids_exact_addgene": all(item["equal"] for item in submitted_plasmid_checks.values()),
            "all_order_vectors_exact_addgene_132777": bool(order_vector_checks)
            and all(item["vs_Addgene_132777"]["equal"] for item in order_vector_checks),
            "all_counts_16": all(
                count == 16
                for count in [len(order["gene_records"]), len(fasta), len(genbanks), len(expected)]
            ),
            "constructs_passing_all_sequence_checks": passed_constructs,
            "all_16_constructs_pass": passed_constructs == 16,
            "all_use_same_reference_cut": len(cut_boundaries) == 1,
        },
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"Audit written to {OUT_JSON}")


if __name__ == "__main__":
    main()
