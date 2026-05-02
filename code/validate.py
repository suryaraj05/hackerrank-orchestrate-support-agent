import argparse
import csv
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
ROOT = CODE_DIR.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

OUTPUT_CSV = ROOT / "support_tickets" / "output.csv"

VALID_STATUS = {"replied", "escalated"}
VALID_REQUEST_TYPE = {"product_issue", "feature_request", "bug", "invalid"}


def _norm(s: str) -> str:
    return (s or "").strip().lower()


def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (ROOT / path_str).resolve()


def validate_schema(output_path: Path | None = None):
    out = output_path or OUTPUT_CSV
    if not out.exists():
        print(f"ERROR: output not found at {out}. Run main.py first.")
        sys.exit(1)

    errors = []
    with open(out, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for i, row in enumerate(rows, 1):
        if row.get("status", "") not in VALID_STATUS:
            errors.append(f"Row {i}: invalid status '{row.get('status')}'")
        if row.get("request_type", "") not in VALID_REQUEST_TYPE:
            errors.append(f"Row {i}: invalid request_type '{row.get('request_type')}'")
        if len(row.get("response", "")) < 20:
            errors.append(f"Row {i}: response too short")
        if len(row.get("justification", "")) < 10:
            errors.append(f"Row {i}: justification too short")
        if row.get("product_area", "") == "":
            errors.append(f"Row {i}: product_area is empty")

    if errors:
        print(f"VALIDATION FAILED — {len(errors)} errors:")
        for e in errors:
            print(f"  {e}")
        sys.exit(1)
    else:
        print(f"VALIDATION PASSED — {len(rows)} rows, all fields valid.")


def _row_lc(row: dict) -> dict:
    return {(k or "").strip().lower(): (v or "") for k, v in row.items()}


def validate_sample_compare(reference_csv: Path, output_csv: Path):
    """Compare expected columns in reference CSV to generated output row-by-row (same order)."""
    if not reference_csv.exists():
        print(f"ERROR: reference sample not found at {reference_csv}")
        sys.exit(1)
    if not output_csv.exists():
        print(f"ERROR: output CSV not found at {output_csv}")
        sys.exit(1)

    with open(reference_csv, newline="", encoding="utf-8") as f:
        ref_rows = list(csv.DictReader(f))
    with open(output_csv, newline="", encoding="utf-8") as f:
        out_rows = list(csv.DictReader(f))

    if len(ref_rows) != len(out_rows):
        print(
            f"ERROR: row count mismatch: reference {len(ref_rows)} vs output {len(out_rows)}"
        )
        sys.exit(1)

    stat_ok = prod_ok = rt_ok = 0
    total = len(ref_rows)

    for ref_row, out_row in zip(ref_rows, out_rows):
        lc = _row_lc(ref_row)
        o_lc = _row_lc(out_row)

        exp_status = _norm(lc.get("status", ""))
        exp_product = _norm(lc.get("product area", lc.get("product_area", "")))
        exp_rt = _norm(lc.get("request type", lc.get("request_type", "")))

        act_status = _norm(o_lc.get("status", ""))
        act_product = _norm(o_lc.get("product_area", ""))
        act_rt = _norm(o_lc.get("request_type", ""))

        if act_status == exp_status:
            stat_ok += 1
        if act_product == exp_product:
            prod_ok += 1
        if act_rt == exp_rt:
            rt_ok += 1

    print(f"Sample rows: {total}")
    print(f"status: {stat_ok}/{total} | product_area: {prod_ok}/{total} | request_type: {rt_ok}/{total}")


def main():
    parser = argparse.ArgumentParser(
        description="Schema-check an output CSV, or compare reference sample vs pipeline output."
    )
    parser.add_argument(
        "--sample",
        metavar="REFERENCE_CSV",
        default=None,
        help="Reference CSV with expected Status / Product Area / Request Type (same row order as output).",
    )
    parser.add_argument(
        "--output",
        metavar="OUTPUT_CSV",
        default=None,
        help="Generated pipeline output CSV to validate or compare.",
    )
    args = parser.parse_args()

    if args.sample or args.output:
        if not args.sample or not args.output:
            print("ERROR: use --sample and --output together for correctness comparison.")
            sys.exit(1)
        validate_sample_compare(_resolve(args.sample), _resolve(args.output))
    else:
        validate_schema()


if __name__ == "__main__":
    main()
