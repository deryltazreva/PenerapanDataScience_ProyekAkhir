"""Initialize an empty local Metabase instance with the student dashboard."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4


URL = os.environ.get("METABASE_URL", "http://localhost:3302")
SOURCE_TABLE = "FROM students WHERE 1=1 [[AND attendance = {{jadwal}}]]"
DROPOUT_SHARE = "AVG(CASE WHEN status = 'Dropout' THEN 1.0 ELSE 0.0 END)"
PERCENT_AXIS = {"graph.y_axis.min": 0, "graph.y_axis.max": 1, "graph.y_axis.auto_range": False}
PERCENT_FORMAT = {"number_style": "percent", "decimals": 1}
DASHBOARD_NAME = "Dropout di Jaya Jaya Institut"
DASHBOARD_DESCRIPTION = (
    "Riwayat studi mahasiswa. Persentase dropout dihitung dari seluruh mahasiswa "
    "di tiap kelompok, termasuk yang masih kuliah. n menunjukkan jumlah mahasiswa. "
    "Gunakan filter Jadwal kuliah untuk melihat kelas siang atau sore."
)
FOCUS_COLOR = "#277b66"
SUPPORT_COLOR = "#59737e"


def request(method, path, payload=None, session=None):
    headers = {"Content-Type": "application/json"}
    if session:
        headers["X-Metabase-Session"] = session
    body = None if payload is None else json.dumps(payload).encode()
    try:
        with urlopen(Request(URL + path, data=body, headers=headers, method=method), timeout=45) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"{method} {path}: HTTP {error.code} {error.read().decode()}") from error


def setup(password):
    properties = request("GET", "/api/session/properties")
    details = {
        "token": properties["setup-token"],
        "user": {
            "first_name": "Reviewer",
            "last_name": "Dicoding",
            "email": "root@mail.com",
            "password": password,
        },
        "prefs": {"site_name": "Jaya Jaya Institut", "allow_tracking": False, "site_locale": "en"},
    }
    return request("POST", "/api/setup", details)["id"]


def make_cards():
    return [
        ("Mahasiswa dalam data", "scalar", f'SELECT COUNT(*) AS "Mahasiswa" {SOURCE_TABLE}', {}, (17, 0, 7, 3)),
        ("Mahasiswa yang dropout", "scalar", f'SELECT COUNT(CASE WHEN status = \'Dropout\' THEN 1 END) AS "Dropout" {SOURCE_TABLE}', {}, (10, 0, 7, 3)),
        ("Persentase dropout", "scalar", f'SELECT {DROPOUT_SHARE} AS "Proporsi dropout" {SOURCE_TABLE}', {
            "column_settings": {'["name","Proporsi dropout"]': PERCENT_FORMAT},
        }, (0, 0, 10, 3)),
        ("Status mahasiswa", "row", f'''
            SELECT CASE status WHEN 'Graduate' THEN 'Lulus' WHEN 'Enrolled' THEN 'Masih kuliah'
                ELSE 'Dropout' END AS "Status", COUNT(*) AS "Mahasiswa"
            {SOURCE_TABLE} GROUP BY status ORDER BY "Mahasiswa" DESC
        ''', chart_options("Status", "Mahasiswa"), (14, 17, 10, 8)),
        ("Dropout dan status uang kuliah", "bar", f'''
            SELECT printf('%s (n=%d)', tuition, COUNT(*)) AS "Pembayaran",
                {DROPOUT_SHARE} AS "Proporsi dropout"
            {SOURCE_TABLE} GROUP BY tuition ORDER BY "Proporsi dropout" DESC
        ''', {**chart_options("Pembayaran"), **PERCENT_AXIS}, (14, 10, 10, 7)),
        ("Dropout menurut porsi mata kuliah yang lulus pada semester 1", "bar", f'''
            WITH groups AS (
                SELECT status, CASE
                    WHEN enrolled = 0 THEN 5
                    WHEN approved = 0 THEN 1
                    WHEN 2 * approved < enrolled THEN 2
                    WHEN approved < enrolled THEN 3 ELSE 4 END AS band
                {SOURCE_TABLE}
            )
            SELECT printf('%s (n=%d)', CASE band WHEN 1 THEN 'Tidak ada yang lulus' WHEN 2 THEN 'Sebagian, <50%'
                WHEN 3 THEN 'Sebagian, ≥50%' WHEN 4 THEN 'Lulus semua' ELSE 'Tidak ambil MK' END,
                COUNT(*)) AS "Mata kuliah lulus",
                {DROPOUT_SHARE} AS "Proporsi dropout"
            FROM groups GROUP BY band ORDER BY band
        ''', {**chart_options("Mata kuliah lulus", color=FOCUS_COLOR), **PERCENT_AXIS}, (0, 3, 24, 7)),
        ("Dropout dan nilai semester 1", "bar", f'''
            WITH groups AS (
                SELECT status, CASE WHEN grade = 0 THEN 1 WHEN grade < 12 THEN 2
                    WHEN grade < 14 THEN 3 ELSE 4 END AS band
                {SOURCE_TABLE}
            )
            SELECT printf('%s (n=%d)', CASE band WHEN 1 THEN '0' WHEN 2 THEN '>0–<12'
                WHEN 3 THEN '12–<14' ELSE '14–20' END, COUNT(*)) AS "Nilai rata-rata",
                {DROPOUT_SHARE} AS "Proporsi dropout"
            FROM groups GROUP BY band ORDER BY band
        ''', {**chart_options("Nilai rata-rata"), **PERCENT_AXIS}, (0, 10, 14, 7)),
        ("Dropout per program studi (min. 30 mahasiswa)", "row", f'''
            SELECT printf('%s (n=%d)', course, COUNT(*)) AS "Program studi", {DROPOUT_SHARE} AS "Proporsi dropout"
            {SOURCE_TABLE} GROUP BY course HAVING COUNT(*) >= 30
            ORDER BY "Proporsi dropout" DESC, course LIMIT 8
        ''', chart_options("Program studi"), (0, 17, 14, 8)),
    ]


def chart_options(dimension, metric="Proporsi dropout", color=SUPPORT_COLOR):
    return {
        "graph.dimensions": [dimension],
        "graph.metrics": [metric],
        "graph.colors": [color],
        "series_settings": {metric: {"color": color}},
        "graph.show_values": True,
        "graph.y_axis.title_text": metric,
        "graph.x_axis.title_text": dimension,
        "column_settings": {'["name","Proporsi dropout"]': PERCENT_FORMAT} if metric == "Proporsi dropout" else {},
    }


def add_card(session, database_id, definition):
    name, display, sql, options, _ = definition
    return request("POST", "/api/card", {
        "name": name,
        "display": display,
        "dataset_query": {
            "database": database_id,
            "type": "native",
            "native": {"query": sql.strip(), "template-tags": {"jadwal": {
                "name": "jadwal", "id": str(uuid4()), "display-name": "Jadwal kuliah", "type": "text",
            }}},
        },
        "visualization_settings": options,
    }, session)["id"]


def main():
    session = setup(os.environ["METABASE_REVIEWER_PASSWORD"])
    database_id = request("POST", "/api/database", {
        "name": "Data historis Jaya Jaya Institut",
        "engine": "sqlite",
        "details": {"db": "/data/students.sqlite"},
        "is_full_sync": True,
    }, session)["id"]
    filter_id = "741e1cca"
    dashboard = request("POST", "/api/dashboard", {
        "name": DASHBOARD_NAME,
        "description": DASHBOARD_DESCRIPTION,
    }, session)
    dashcards = []
    for index, definition in enumerate(make_cards(), start=1):
        card_id = add_card(session, database_id, definition)
        col, row, width, height = definition[-1]
        dashcards.append({
            "id": -index, "card_id": card_id, "col": col, "row": row, "size_x": width, "size_y": height,
            "parameter_mappings": [{
                "parameter_id": filter_id, "card_id": card_id, "target": ["variable", ["template-tag", "jadwal"]],
            }],
        })
    dashboard = request("PUT", f'/api/dashboard/{dashboard["id"]}', {
        "parameters": [{
            "id": filter_id, "name": "Jadwal kuliah", "slug": "jadwal_kuliah", "type": "string/=",
            "sectionId": "string", "values_source_type": "static-list",
            "values_source_config": {"values": ["Siang", "Sore"]}, "isMultiSelect": False,
        }],
        "dashcards": dashcards,
    }, session)
    print(f'{URL}/dashboard/{dashboard["id"]}')


if __name__ == "__main__":
    main()
