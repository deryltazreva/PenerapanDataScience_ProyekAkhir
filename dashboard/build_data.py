"""Build the portable SQLite source used by the Metabase dashboard."""

import csv
import sqlite3
from contextlib import closing
from pathlib import Path


FOLDER = Path(__file__).resolve().parent
COURSES = {
    33: "Teknologi Produksi Biofuel",
    171: "Animasi dan Desain Multimedia",
    8014: "Pekerjaan Sosial (sore)",
    9003: "Agronomi",
    9070: "Desain Komunikasi",
    9085: "Keperawatan Hewan",
    9119: "Teknik Informatika",
    9130: "Studi Kuda",
    9147: "Manajemen",
    9238: "Pekerjaan Sosial",
    9254: "Pariwisata",
    9500: "Keperawatan",
    9556: "Kesehatan Gigi dan Mulut",
    9670: "Periklanan dan Manajemen Pemasaran",
    9773: "Jurnalisme dan Komunikasi",
    9853: "Pendidikan Dasar",
    9991: "Manajemen (sore)",
}


def student_values(row):
    approved = int(row["Curricular_units_1st_sem_approved"])
    enrolled = int(row["Curricular_units_1st_sem_enrolled"])
    return (
        COURSES[int(row["Course"])],
        ("Sore", "Siang")[int(row["Daytime_evening_attendance"])],
        row["Status"],
        ("Belum lunas", "Lunas")[int(row["Tuition_fees_up_to_date"])],
        approved,
        enrolled,
        float(row["Curricular_units_1st_sem_grade"]),
    )


def build_database(csv_path, database_path):
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        students = [student_values(row) for row in csv.DictReader(source, delimiter=";")]

    with closing(sqlite3.connect(database_path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DROP TABLE IF EXISTS students")
        db.execute("""
            CREATE TABLE students (
                course TEXT NOT NULL,
                attendance TEXT NOT NULL CHECK (attendance IN ('Siang', 'Sore')),
                status TEXT NOT NULL CHECK (status IN ('Graduate', 'Enrolled', 'Dropout')),
                tuition TEXT NOT NULL CHECK (tuition IN ('Lunas', 'Belum lunas')),
                approved INTEGER NOT NULL CHECK (approved BETWEEN 0 AND enrolled),
                enrolled INTEGER NOT NULL CHECK (enrolled >= 0),
                grade REAL NOT NULL CHECK (grade BETWEEN 0 AND 20)
            )
        """)
        db.executemany("INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?)", students)


if __name__ == "__main__":
    build_database(FOLDER.parent / "data" / "data.csv", FOLDER / "students.sqlite")
