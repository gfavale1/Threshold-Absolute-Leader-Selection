"""Download only explicitly registered datasets; verify SHA-256 before use."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("id", "url", "sha256", "filename", "format", "delimiter", "skip_rows",
          "component_policy", "license", "source_note")


def manifest(path=ROOT / "datasets/manifest.csv"):
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Invalid manifest header")

        rows = list(reader)

    result = {}

    for r in rows:
        if None in r or any(r.get(k) is None for k in FIELDS):
            raise ValueError("Malformed manifest row")

        if not r["id"] or not all(c.isalnum() or c in "-_" for c in r["id"]):
            raise ValueError("Unsafe dataset ID")

        if r["id"] in result or not r["filename"] or Path(r["filename"]).name != r["filename"] or r["filename"] in {".", ".."}:
            raise ValueError("Duplicate ID or unsafe filename")

        if len(r["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in r["sha256"]):
            raise ValueError("Lowercase SHA-256 is required")

        if r["format"] not in {"edgelist", "edgelist.gz"} or r["delimiter"] not in {"whitespace", "comma", "tab"}:
            raise ValueError("Unsupported dataset format")

        if int(r["skip_rows"]) < 0 or r["component_policy"] not in {"reject", "largest"}:
            raise ValueError("Invalid preprocessing settings")

        if not r["license"].strip() or not r["source_note"].strip():
            raise ValueError("License and provenance required")

        if urlparse(r["url"]).scheme not in {"https", "file"}:
            raise ValueError("Only HTTPS or explicitly allowed local file URLs")

        result[r["id"]] = r
    return result


def sha256(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(row, raw_dir=ROOT / "datasets/raw", *, allow_local=False, timeout=60):
    base = Path(raw_dir) / row["id"]
    base.mkdir(parents=True, exist_ok=True)
    target = base / row["filename"]

    if target.exists() and sha256(target) == row["sha256"]:
        return target

    scheme = urlparse(row["url"]).scheme

    if scheme != "https" and not (scheme == "file" and allow_local):
        raise ValueError("Local file sources require --allow-local")

    tmp = None

    try:
        with tempfile.NamedTemporaryFile(dir=base, delete=False) as out:
            tmp = Path(out.name)
            with urlopen(row["url"], timeout=timeout) as response:
                final_scheme = urlparse(response.geturl()).scheme
                if final_scheme != scheme:
                    raise ValueError("Download redirected to a different scheme")
                shutil.copyfileobj(response, out)

        if sha256(tmp) != row["sha256"]:
            raise ValueError("SHA-256 mismatch; download rejected")

        tmp.replace(target)
        return target
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", default=ROOT / "datasets/manifest.csv")
    p.add_argument("--id", action="append")
    p.add_argument("--raw-dir", default=ROOT / "datasets/raw")
    p.add_argument("--allow-local", action="store_true")
    args = p.parse_args()
    rows = manifest(args.manifest)

    if not rows:
        p.error("Manifest is empty; register approved datasets first")

    for key in args.id or sorted(rows):
        print(fetch(rows[key], args.raw_dir, allow_local=args.allow_local))


if __name__ == "__main__":
    main()
