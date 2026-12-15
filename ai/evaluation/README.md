# AI evaluation

This package will hold evaluation datasets, metric scripts and notebooks.

Planned metrics (SRS section 7.5 / 11.6):

- Classification: accuracy, precision, recall, F1, confusion matrix.
- Duplicate detection: precision/recall on a labeled pair set.
- Severity: agreement with staff-assigned priority (weighted kappa).

Until labeled data exists, the AI modules in `ai/` are deterministic,
advisory-only rules. No accuracy claims should be made in reports without
running the evaluation scripts on a labeled dataset.
