"""Load the data and run the SQL queries."""
import csv
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def load_csv(con: sqlite3.Connection, table: str, path: Path) -> int:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())
    con.executemany(
        f"INSERT INTO {table} ({', '.join(cols)}) "
        f"VALUES ({', '.join('?' * len(cols))})",
        [[r[c] if r[c] != "" else None for c in cols] for r in rows])
    return len(rows)

def main() -> None:
    con = sqlite3.connect(":memory:")
    con.create_function("POWER", 2, math.pow)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    n1 = load_csv(con, "generation_by_source",
                  ROOT / "data" / "generation_by_source.csv")
    n2 = load_csv(con, "comparison_by_country",
                  ROOT / "data" / "comparison_by_country.csv")
    print(f"Loaded {n1} generation rows, {n2} comparison rows.\n")

    sql = (ROOT / "sql" / "queries.sql").read_text()
    statements = [s.strip() for s in sql.split(";\n")
                  if "SELECT" in s.upper()]
    for i, stmt in enumerate(statements, 1):
        cur = con.execute(stmt)
        rows = cur.fetchall()
        print(f"--- Query {i}: {len(rows)} rows ---")
        print(" | ".join(d[0] for d in cur.description))
        for row in rows:
            print(" | ".join("NULL" if v is None else str(v) for v in row))
        print()
    print(f"All {len(statements)} queries ran successfully.")

if __name__ == "__main__":
    main()
