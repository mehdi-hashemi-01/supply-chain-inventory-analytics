"""Optional. Run only with the project inputs and a local AdventureWorks2022 SQL Server."""
from pathlib import Path
import csv
from contextlib import closing

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"
DRIVER = "ODBC Driver 18 for SQL Server"


def main():
    query = (ROOT / "sql" / "18_product_context.sql").read_text(encoding="utf-8")
    target = ROOT / "dataset" / "processed" / "18_product_context.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = (f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};"
                  "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;")
    with closing(pyodbc.connect(connection, timeout=15)) as db:
        cursor = db.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        if len(rows) != 504 or len({r[0] for r in rows}) != 504:
            raise ValueError("Expected 504 unique products. Check the database.")
        temp = target.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([column[0] for column in cursor.description])
            writer.writerows(rows)
        temp.replace(target)
    print(f"Saved {len(rows)} products to {target}. Run the analysis again.")


if __name__ == "__main__":
    main()
