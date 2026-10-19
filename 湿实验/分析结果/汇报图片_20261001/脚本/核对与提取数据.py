"""Read original measurements and AB1 files; preserve all original records."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import struct

import openpyxl

HERE = Path(__file__).resolve().parents[1]
WET = HERE.parent
ROOT = WET.parents[2]
RESULTS = WET / '我的实验结果'
ANALYSIS = WET / '02_扩增与测序/交付文件/Sanger重测分析_20260928'
DATA = HERE / '作图数据'
LOCUS_ORDER = ['FANCF', 'DNMT1', 'HEK3', 'EMX1']
MEASURED = ['FANCF', 'HEK3', 'EMX1']
sources = {}


def sha(path):
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    sources[str(path.relative_to(ROOT))] = value
    return value


def tsv(path):
    sha(path)
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def write_csv(name, records):
    with (DATA / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def abif(path):
    """Read the documented ABIF directory; processed traces retain integer values."""
    blob = path.read_bytes()
    assert blob[:4] == b'ABIF'
    fmt = '>4sIHHIIII'
    root = struct.unpack_from(fmt, blob, 6)
    raw = {}
    for i in range(root[4]):
        offset = root[6] + i * 28
        name, number, kind, size, count, length, location, _ = struct.unpack_from(fmt, blob, offset)
        key = name.decode() + str(number)
        payload = blob[offset + 20:offset + 20 + length] if length <= 4 else blob[location:location + length]
        assert len(payload) == length
        if key in ['FWO_1', 'PBAS2', 'PCON2']:
            raw[key] = payload
        elif key in ['PLOC2', 'DATA9', 'DATA10', 'DATA11', 'DATA12']:
            assert kind == 4 and size == 2
            raw[key] = list(struct.unpack('>' + 'h' * count, payload))
    sequence = raw['PBAS2'].rstrip(b'\0').decode()
    order = raw['FWO_1'].decode()
    assert sorted(order) == list('ACGT')
    result = dict(sequence=sequence, quality=list(raw['PCON2']), peaks=raw['PLOC2'],
                  channels={base: raw['DATA' + str(9 + order.index(base))] for base in 'ACGT'})
    assert len(result['sequence']) == len(result['quality']) == len(result['peaks'])
    return result


def main():
    proof_path = RESULTS / '结果整理_20260928/核验依据/核验记录.json'
    sha(proof_path)
    proof = json.loads(proof_path.read_text())
    workbook_path = RESULTS / 'TFM AGE/gDNA定量.xlsx'
    assert sha(workbook_path) == proof['gDNA_file_sha256']
    workbook = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    sheet = list(workbook['Sheet1'].values)
    assert sheet[0] == ('样品', '第一组', '备注', '第二组', '备注')
    genes = {'F': 'FANCF', 'D': 'DNMT1', 'H': 'HEK3', 'E': 'EMX1'}
    dna = [dict(sample=f'{genes[row[0][0]]}-{row[0][1:]}-{plate}', locus=genes[row[0][0]],
                group=row[0][1:], plate=plate, concentration_ng_uL=float(row[column]),
                source_note=row[column + 1] or '')
           for row in sheet[1:] if row[0] is not None for plate, column in [(1, 1), (2, 3)]]
    workbook.close()
    assert len(dna) == len({row['sample'] for row in dna}) == 40
    prior_dna = {row['sample']: row for row in proof['gDNA_records']}
    for row in dna:
        assert row['concentration_ng_uL'] == prior_dna[row['sample']]['concentration_ng_uL']
        assert row['source_note'] == (prior_dna[row['sample']]['note'] or '')
    write_csv('W03_DNA浓度_全部40份样品.csv', dna)

    current = tsv(ANALYSIS / '逐样品指标.tsv')
    previous_path = WET / '02_扩增与测序/分析过程/Sanger分析_20260923/traces.json'
    sha(previous_path)
    previous = json.loads(previous_path.read_text())
    first_dir = RESULTS / '王赫逸_2180510844_测序结果'
    repeat_dir = RESULTS / '王赫逸_2180512413_测序结果'
    assert len(previous) == len(list(first_dir.glob('*.ab1'))) == 60
    assert len(current) == len(list(repeat_dir.glob('*.ab1'))) == 30
    for row in previous:
        assert sha(first_dir / row['file']) == row['sha256']
    first_f = {row['sample']: row for row in previous if row['direction'] == 'F'}
    new_raw = {}
    for row in current:
        path = repeat_dir / row['file']
        assert sha(path) == row['sha256']
        raw = new_raw[row['sample']] = abif(path)
        target = int(row['target_call_pos1']) - 1
        assert raw['sequence'][target] == row['target_called'] == row['WT']
        assert raw['quality'][target] == int(row['target_Q'])
        values = {base: raw['channels'][base][raw['peaks'][target]] for base in 'ACGT'}
        calculated = 100 * values[row['ALT']] / sum(values.values())
        assert abs(calculated - float(row['ALT_height_pct'])) < 1e-9
    qc = [dict(sample=row['sample'], locus=row['locus'], group=row['group'], plate=int(row['plate']),
               paired_positions=int(row['paired_positions']),
               initial_quality_Q=float(row['old_median_Q_matched']),
               repeat_quality_Q=float(row['new_median_Q_matched']),
               initial_mixed_positions_pct=float(row['old_mixed_pct_matched']),
               repeat_mixed_positions_pct=float(row['new_mixed_pct_matched']),
               target_quality_Q=int(row['target_Q']), target_basecall_position=int(row['target_call_pos1']),
               initial_file=first_f[row['sample']]['file'], repeat_file=row['file']) for row in current]
    assert Counter(row['locus'] for row in qc) == dict.fromkeys(MEASURED, 10)
    write_csv('W05_Sanger质量_同一样品配对数据.csv', qc)

    selected = []
    for gene in MEASURED:
        sample = gene + '-C-1'
        old = first_f[sample]
        new = next(row for row in current if row['sample'] == sample)
        old_raw = abif(first_dir / old['file'])
        assert old_raw['sequence'] == old['called_sequence']
        for stage, raw, center, path in [
            ('Initial', old_raw, int(old['edit_basecall_1']) - 1, first_dir / old['file']),
            ('Repeat', new_raw[sample], int(new['target_call_pos1']) - 1, repeat_dir / new['file']),
        ]:
            # Use equal 25-base windows and retain every processed scan in each window.
            positions = list(range(center - 12, center + 13))
            peaks = [raw['peaks'][i] for i in positions]
            scans = list(range(peaks[0], peaks[-1] + 1))
            selected.append(dict(sample=sample, locus=gene, stage=stage,
                                 source=str(path.relative_to(ROOT)), sha256=sha(path),
                                 relative_positions=list(range(-12, 13)), peaks=peaks,
                                 basecalls=''.join(raw['sequence'][i] for i in positions),
                                 quality=[raw['quality'][i] for i in positions], scans=scans,
                                 traces={base: [raw['channels'][base][i] for i in scans] for base in 'ACGT'}))
    (DATA / 'W06_Sanger峰图_原始处理信号窗口.json').write_text(json.dumps(selected, ensure_ascii=False))

    gel_choices = [('FANCF', '260920 (FC-F4)^2+FC(2)+negtive.tif', '20 Sep 2026'),
                   ('HEK3', '260921 (HC-H4)^2+H1(2)+negtive.tif', '21 Sep 2026'),
                   ('EMX1', '260921 (EC-E4)^2+E1(1).tif', '21 Sep 2026')]
    gels = []
    for gene, name, date in gel_choices:
        path = RESULTS / 'TFM AGE' / name
        gels.append(dict(locus=gene, source=str(path.relative_to(ROOT)), sha256=sha(path),
                         date=date, crop=[260, 450, 2420, 1840],
                         intensity_mapping='full 16-bit range 0 to 65535; no nonlinear or local contrast adjustment'))
    (DATA / 'W04_电泳原图与显示范围.json').write_text(json.dumps(gels, ensure_ascii=False, indent=2))

    coverage = []
    for gene in LOCUS_ORDER:
        coverage.append(dict(locus=gene, expected_edit=dict(FANCF='A→C', DNMT1='A→G', HEK3='T→A', EMX1='G→T')[gene],
                             pegRNA_designs=4, current_plates=2, DNA_samples=10,
                             PCR='Optimize' if gene == 'DNMT1' else '10 samples',
                             Sanger_samples=0 if gene == 'DNMT1' else 10,
                             NGS_status='Next', ranking_status='Next'))
    write_csv('W02_四个位点进展.csv', coverage)

    plan = WET / '实验计划/TFM_HeLa_PE2_课题方案_20260928.md'
    report = WET / '实验计划/TFM_湿实验方案与完成进度_20260929.md'
    sha(plan); sha(report)
    verification = dict(status='PASS', presentation_created='2026-10-01', measurement_cutoff='2026-09-28',
                        sources=sources, original_files_preserved=True,
                        DNA_samples=40, DNA_min_ng_uL=min(row['concentration_ng_uL'] for row in dna),
                        DNA_max_ng_uL=max(row['concentration_ng_uL'] for row in dna),
                        initial_AB1_records=60, repeat_AB1_records=30, unique_sequenced_samples=30,
                        all_90_raw_hashes_matched=True, all_30_repeat_target_basecalls_and_Q_verified=True,
                        paired_qc_metrics='Existing matched-reference-position analysis; raw hashes reverified.',
                        current_design='2 plates, 4 loci, 4 pegRNAs and one empty-vector control per locus',
                        planned_design='3 independent biological replicates, 60 cell samples, 15 NGS libraries',
                        trace_selection='Same empty-vector sample at each sequenced locus, plate 1; both sequencing rounds.',
                        trace_display='Each displayed 25-base window is normalized by its own largest processed signal.',
                        editing_quantification_status='Pending targeted NGS; no editing efficiency inferred from Sanger peaks.')
    (DATA / '来源与核验.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2))
    print(json.dumps({key: verification[key] for key in ['status', 'DNA_samples', 'initial_AB1_records',
                                                       'repeat_AB1_records', 'unique_sequenced_samples']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
