# PolicyContext provenance

The selector design was audited from the server-owned project at
`/home/z/Projects/PolicyContext` on 2026-08-11.

- Repository HEAD during audit: `6cbc8cd33892d6a7cb14dfb8e8670052b0a84dbf`.
- Formal all-51 report: `Ours no LS` ranks second overall, ahead of
  validation-tuned QCT, Facility Location, pooled kNN, and CRUMB.
- Report SHA-256:
  `79f7bdf8d121f5ec87680014983ea36316d124ce426a8a0967023e58e2eb6152`.
- Inspected selector file SHA-256:
  `887c082cb972872a842df2a2b777a0441adc097f433a35e9b6b872d28dd0899c`.

The inspected selector file was untracked in PolicyContext at audit time, so
its content hash is the precise provenance identifier. This experiment does
not import PolicyContext at runtime. Its local implementation keeps the
balanced-floor and query-conditioned transfer stages, and replaces class
labels with training-outcome quantile bins only for constructing the floor.
Classification probability correction is not applicable to regression and is
omitted.
