# Dataset ingestion

No third-party network is included or pre-approved. `manifest.csv` is intentionally header-only. Register each approved dataset with the columns below, using the original publisher's URL, actual SHA-256 checksum, license and provenance. Do not fabricate these fields.

| Field | Meaning |
|---|---|
| id | Unique safe identifier |
| url | HTTPS URL; local file URLs only with explicit `--allow-local` |
| sha256 | Actual lowercase hexadecimal SHA-256 |
| filename | Safe basename for downloaded bytes |
| format | `edgelist` or `edgelist.gz` |
| delimiter | `whitespace`, `comma`, or `tab` |
| skip_rows | Nonnegative count of initial header lines |
| component_policy | `reject` or `largest` (deterministic ties) |
| license | Actual rights / license information |
| source_note | Publisher, citation and preprocessing authorization |

```bash
python -m datasets.download --id <approved-id>
python -m datasets.preprocess --id <approved-id>
```

Downloads are staged and checksum-verified before being accepted. Cached files are verified again. Preprocessing accepts two endpoint columns, ignores comments/blank lines, removes loops and duplicates with recorded counts, and deterministically relabels vertices. Largest-component extraction is explicit and recorded; it changes the population and must be justified. Processed JSON retains original labels, source hash, transformation and licensing metadata. The experiment runner applies the specified zero-leader and rational threshold distributions to the processed graph and writes a complete TALS instance JSON for each run. Input files are not tracked in Git. Synthetic JSON examples are shipped under `examples/` in this directory.
