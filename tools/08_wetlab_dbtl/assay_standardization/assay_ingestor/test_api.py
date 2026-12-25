import csv
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from api import call, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def _write_minimal_xlsx(xlsx_path: Path, rows: list[list[str | float]]) -> None:
    def col_ref(c: int, r: int) -> str:
        return f"{chr(ord('A') + c)}{r}"

    row_xml = []
    for r_idx, row in enumerate(rows, start=1):
        cells = []
        for c_idx, val in enumerate(row):
            ref = col_ref(c_idx, r_idx)
            if isinstance(val, (int, float)):
                cells.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                esc = str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{esc}</t></is></c>')
        row_xml.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml)}</sheetData>'
        '</worksheet>'
    )
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/></sheets>'
        '</workbook>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    with zipfile.ZipFile(xlsx_path, "w") as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def test_assay_ingestor() -> None:
    out = run(**request)
    assert out["tool"] == "assay_ingestor"
    assert out["total_rows"] == 31
    assert out["non_blank_variants"] == 30
    assert out["lineage_mismatch_count"] == 0
    stages = [e["stage"] for e in out["lifecycle_events"]]
    assert stages == ["VALIDATING", "READY_TO_EXECUTE", "EXECUTING", "EVALUATING", "SUCCEEDED_FULL"]

    # Blank subtraction and WT normalization on plate_1 (blank=0.4, WT raw=10.4 -> net=10.0, Tm=57.2)
    wt = next(r for r in out["normalized_records"] if r["variant_id"] == "XYL_01")
    assert abs(wt["net_specific_activity"] - 10.0) < 1e-6
    assert abs(wt["activity_fold_change"] - 1.0) < 1e-6
    assert abs(wt["delta_tm_celsius"] - 0.0) < 1e-6

    # PETase 30-sample fixture check
    pet_out = run(assay_path="examples/petase_30_assay.csv", enzyme_system="petase_hydrolase")
    assert pet_out["non_blank_variants"] == 30
    assert pet_out["plates"]["plate_pet1"]["wt_tm_celsius"] == 46.5

    # XLSX ingestion + high CV replicate warning + NDJSON CLI output
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        xlsx = tmp_dir / "plate.xlsx"
        _write_minimal_xlsx(
            xlsx,
            [
                ["variant_id", "mutations", "specific_activity", "tm_celsius", "is_control", "plate_id"],
                ["BLK", "", 1.0, "", "blank", "p1"],
                ["WT", "", 11.0, 55.0, "WT", "p1"],
                ["VAR_DUP", "A12G", 21.0, 59.0, "", "p1"],
                ["VAR_DUP", "A12G", 11.0, 55.0, "", "p1"],
            ],
        )
        out_dir = tmp_dir / "out"
        proc = subprocess.run(
            [sys.executable, "-B", str(TOOL_DIR / "api.py"), "--out", str(out_dir), "--ndjson"],
            input=json.dumps({"assay_path": str(xlsx), "cv_threshold": 0.10}),
            text=True,
            capture_output=True,
            check=True,
        )
        nd_lines = [json.loads(line) for line in proc.stdout.strip().splitlines()]
        assert [x["stage"] for x in nd_lines] == ["VALIDATING", "READY_TO_EXECUTE", "EXECUTING", "EVALUATING", "SUCCEEDED_FULL"]
        res_json = json.loads((out_dir / "results.json").read_text(encoding="utf-8"))
        assert res_json["high_cv_warning_count"] == 1
        assert (out_dir / "normalized_assay.csv").is_file()
        assert (out_dir / "normalized_assay.json").is_file()
        assert (out_dir / "events.ndjson").is_file()

    # Invalid inputs
    for bad in [{}, {"csv_text": ""}, {"assay_path": "/nonexistent.csv"}, {"unknown_arg": 1}]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "assay_ingestor"


if __name__ == "__main__":
    test_assay_ingestor()
    print("assay_ingestor test_api.py PASSED")
