-- Reproducible report-source queries for the repaired v1.1 audit.
-- Run from the repository root with:
--   sqlite3 :memory: ".read workspace/wangheyi/reports/unified_v1_1_audit_2026-08-11/report_source.sql"

CREATE TEMP TABLE audit_document (doc TEXT NOT NULL);

INSERT INTO audit_document (doc)
VALUES (
  CAST(
    readfile(
      'workspace/wangheyi/reports/unified_v1_1_audit_2026-08-11/audit_results_after_repair.json'
    ) AS TEXT
  )
);

CREATE TEMP VIEW audit_checks AS
SELECT
  json_extract(value, '$.category') AS category,
  json_extract(value, '$.name') AS check_name,
  json_extract(value, '$.passed') AS passed,
  json_extract(value, '$.severity_if_failed') AS severity_if_failed,
  json_extract(value, '$.evidence') AS evidence
FROM audit_document, json_each(doc, '$.checks');

-- Headline totals used by the metric strip.
SELECT
  COUNT(*) AS checks,
  SUM(passed = 1) AS passed,
  SUM(passed = 0 AND severity_if_failed = 'medium') AS medium_findings,
  SUM(passed = 0 AND severity_if_failed = 'low') AS low_findings
FROM audit_checks;

-- The 78 checks grouped into the seven report domains.
WITH mapped AS (
  SELECT
    CASE
      WHEN category IN ('manifest', 'provenance', 'raw_mirror', 'source_workbooks')
        THEN '源文件与来源追踪'
      WHEN category IN ('canonicalization', 'designs', 'identifiers')
        THEN 'canonical 与标识符'
      WHEN category IN ('tasks_on_target', 'quarantine')
        THEN 'on-target 与隔离'
      WHEN category IN ('features', 'tasks_chromatin', 'tasks_mismatch')
        THEN '任务与特征连接'
      WHEN category IN ('source_recalculation', 'recoveries')
        THEN '序列语义与恢复'
      WHEN category IN ('overlap', 'downstream_readiness')
        THEN '重叠、分割与下游'
      WHEN category = 'metadata'
        THEN '版本元数据'
    END AS domain,
    passed
  FROM audit_checks
)
SELECT
  domain,
  SUM(passed = 1) AS passed,
  SUM(passed = 0) AS findings,
  COUNT(*) AS total,
  ROUND(AVG(passed), 6) AS pass_rate
FROM mapped
GROUP BY domain
ORDER BY total DESC, domain;

-- Exact failed checks and their machine-readable evidence. The repaired
-- package is expected to return zero rows.
SELECT
  severity_if_failed,
  category,
  check_name,
  evidence
FROM audit_checks
WHERE passed = 0
ORDER BY CASE severity_if_failed WHEN 'medium' THEN 1 ELSE 2 END, category;

-- Materialized training view counts and exclusions.
SELECT
  json_extract(doc, '$.profiles.training_view.full_task_rows') AS full_task_rows,
  json_extract(doc, '$.profiles.training_view.training_view_rows') AS training_view_rows,
  json_extract(doc, '$.profiles.training_view.excluded_rows') AS excluded_rows
FROM audit_document;

-- Frozen PE2max route counts used by the report.
SELECT
  key AS cell_line,
  json_extract(value, '$.rows') AS rows,
  json_extract(value, '$.targets') AS targets,
  json_extract(value, '$.designs') AS designs
FROM audit_document,
     json_each(doc, '$.profiles.strict_route.by_cell')
ORDER BY cell_line;
