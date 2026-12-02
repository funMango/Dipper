# onto_v2.m_camera_its 적재. 규칙: ontology.yaml classes.CollectionCamera.load
# 사용: python load_m_camera_its.py <엑셀 경로> <대상 DuckDB 경로>
# 접속 정보 열은 읽지 않는다. OR REPLACE를 쓰지 않는다. 원본 행 값을 출력하지 않는다.

from __future__ import annotations

import argparse
import os
import re
import sys

VALID_OLD = re.compile(r"BC(\d{3}P|LK\dP)\d{4}")
SHEET = "카메라별"
SOURCE = "민호님_첨부_1202.xlsx"
SOURCE_DATE = "2026-12-02"
USECOLS = [
    "카메라ID",
    "카메라ID_OLD",
    "카메라이름",
    "카메라유형",
    "교차로ID",
    "DB접근로ID(CAM_DESP_WEB 매칭)",
    "카메라 기준 DB접근로ID",
    "매칭결과",
]

CREATE_SQL = """
CREATE TABLE onto_v2.m_camera_its (
  its_camera_id VARCHAR PRIMARY KEY,
  cmr_id VARCHAR,
  cmr_id_source VARCHAR,
  its_type VARCHAR,
  its_type_group VARCHAR,
  is_collection BOOLEAN NOT NULL,
  node_id VARCHAR,
  acsr_id VARCHAR,
  acsr_id_camera VARCHAR,
  match_status VARCHAR,
  id_status VARCHAR,
  source VARCHAR,
  source_date DATE
)
"""

INSERT_SQL = """
INSERT INTO onto_v2.m_camera_its
WITH n AS (
  SELECT r.its_camera_id, min(m.cmr_id) AS resolved_cmr_id, count(m.cmr_id) AS k
  FROM raw r
  LEFT JOIN onto_v2.m_cmr_inf m ON m.cmr_nm = r.cmr_nm
  WHERE r.cmr_id IS NULL
  GROUP BY 1
)
SELECT
  r.its_camera_id,
  coalesce(r.cmr_id, CASE WHEN n.k = 1 THEN n.resolved_cmr_id END),
  CASE
    WHEN r.cmr_id IS NOT NULL THEN '엑셀 OLD ID'
    WHEN n.k = 1 THEN '이름 정확히 1건 일치(m_cmr_inf.cmr_nm)'
  END,
  r.its_type,
  r.its_type_group,
  r.is_collection,
  r.node_id,
  r.acsr_id,
  r.acsr_id_camera,
  r.match_status,
  r.id_status,
  r.source,
  CAST(r.source_date AS DATE)
FROM raw r
LEFT JOIN n USING (its_camera_id)
"""


def _cell(v):
    if v is None:
        return None
    if isinstance(v, float) and v != v:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    if s == "" or s.lower() == "nan" or s == "#N/A":
        return None
    return s


def _type_group(typ):
    if typ == "교차로":
        return "교차로"
    if typ == "과포화":
        return "과포화"
    return "도로구간"


def _id_status(old):
    if old is not None and VALID_OLD.fullmatch(old):
        return "정상"
    if old is None:
        return "OLD ID 없음"
    return f"OLD ID 무효({old})"


def _match_status(raw):
    if raw is None:
        return None
    if raw == "일치":
        return "WEB일치"
    if raw.startswith("교차로내 방향없음"):
        return "교차로내 방향없음"
    return raw


def _read_excel(path):
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    if SHEET not in wb.sheetnames:
        raise SystemExit(f"sheet not found: {SHEET}")
    it = wb[SHEET].iter_rows(values_only=True)
    header = next(it)
    names = [str(h) if h is not None else "" for h in header]
    missing = [c for c in USECOLS if c not in names]
    if missing:
        raise SystemExit("required columns missing")
    idx = {c: names.index(c) for c in USECOLS}
    out = []
    for row in it:
        its = _cell(row[idx["카메라ID"]])
        if not its:
            continue
        typ = _cell(row[idx["카메라유형"]])
        old = _cell(row[idx["카메라ID_OLD"]])
        status = _id_status(old)
        grp = _type_group(typ)
        out.append(
            (
                its,
                old if status == "정상" else None,
                _cell(row[idx["카메라이름"]]),
                typ,
                grp,
                grp == "교차로",
                _cell(row[idx["교차로ID"]]),
                _cell(row[idx["DB접근로ID(CAM_DESP_WEB 매칭)"]]),
                _cell(row[idx["카메라 기준 DB접근로ID"]]),
                _match_status(_cell(row[idx["매칭결과"]])),
                status,
                SOURCE,
                SOURCE_DATE,
            )
        )
    wb.close()
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Load onto_v2.m_camera_its from the collection-camera Excel."
    )
    parser.add_argument("excel", help="path to 민호님_첨부_1202.xlsx")
    parser.add_argument("duckdb", help="path to target DuckDB file")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.excel):
        raise SystemExit("excel path not found")
    if not os.path.isfile(args.duckdb):
        raise SystemExit("duckdb path not found")

    rows = _read_excel(args.excel)
    if not rows:
        raise SystemExit("no camera rows with an ITS id")

    import duckdb

    con = duckdb.connect(args.duckdb)
    committed = False
    counts = None
    try:
        con.execute("BEGIN TRANSACTION")
        exists = con.execute(
            "SELECT count(*) FROM information_schema.tables "
            "WHERE table_schema = 'onto_v2' AND table_name = 'm_camera_its'"
        ).fetchone()[0]
        if exists:
            raise SystemExit("onto_v2.m_camera_its already exists (no OR REPLACE, not dropping)")
        con.execute(CREATE_SQL)
        con.execute(
            "CREATE TEMP TABLE raw ("
            "its_camera_id VARCHAR, cmr_id VARCHAR, cmr_nm VARCHAR, its_type VARCHAR, "
            "its_type_group VARCHAR, is_collection BOOLEAN, node_id VARCHAR, acsr_id VARCHAR, "
            "acsr_id_camera VARCHAR, match_status VARCHAR, id_status VARCHAR, source VARCHAR, "
            "source_date VARCHAR)"
        )
        con.executemany("INSERT INTO raw VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        con.execute(INSERT_SQL)
        counts = con.execute(
            "SELECT count(*), "
            "count(*) FILTER (WHERE is_collection), "
            "count(*) FILTER (WHERE NOT is_collection), "
            "count(*) FILTER (WHERE cmr_id_source <> '엑셀 OLD ID'), "
            "count(*) FILTER (WHERE cmr_id IS NULL) "
            "FROM onto_v2.m_camera_its"
        ).fetchone()
        if counts != (1476, 1038, 438, 3, 0):
            raise SystemExit(
                "unexpected counts, rolled back: "
                f"rows={counts[0]} collection={counts[1]} non={counts[2]} "
                f"name_resolved={counts[3]} no_cmr={counts[4]}"
            )
        con.execute("COMMIT")
        committed = True
    finally:
        if not committed:
            try:
                con.execute("ROLLBACK")
            except Exception:
                pass
        con.close()

    print(
        "loaded onto_v2.m_camera_its: "
        f"rows={counts[0]} collection={counts[1]} non_collection={counts[2]} "
        f"name_resolved={counts[3]} no_cmr_id={counts[4]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
