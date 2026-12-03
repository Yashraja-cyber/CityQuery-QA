"""Run repeatable SQLite checks against the six-city tutorial snapshot."""

import argparse
import csv
import io
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

DATABASE = Path(__file__).with_name("city_database.sqlite")


@dataclass(frozen=True)
class Check:
    name: str
    expected: int
    sql: str


CHECKS = (
    Check("City row count", 6, "SELECT COUNT(*) FROM city_stats"),
    Check(
        "Rows with a missing city or state", 0,
        """SELECT COUNT(*) FROM city_stats
           WHERE NULLIF(TRIM(city_name, char(9, 10, 11, 12, 13, 32)), '') IS NULL
              OR NULLIF(TRIM(state, char(9, 10, 11, 12, 13, 32)), '') IS NULL""",
    ),
    Check(
        "Duplicate city/state groups", 0,
        """SELECT COUNT(*) FROM (
               SELECT LOWER(TRIM(city_name, char(9, 10, 11, 12, 13, 32))),
                      LOWER(TRIM(state, char(9, 10, 11, 12, 13, 32)))
               FROM city_stats
               GROUP BY 1, 2
               HAVING COUNT(*) > 1
           )""",
    ),
    Check(
        "Rows with an invalid population", 0,
        """SELECT COUNT(*) FROM city_stats
           WHERE typeof(population) <> 'integer' OR population <= 0""",
    ),
    Check(
        "Houston population", 2_303_000,
        """SELECT population FROM city_stats
           WHERE city_name = 'Houston' AND state = 'Texas'""",
    ),
    Check("Total population", 18_324_770, "SELECT SUM(population) FROM city_stats"),
)


@dataclass(frozen=True)
class Result:
    check: Check
    actual: object

    @property
    def status(self):
        return "PASS" if self.check.expected == self.actual else "FAIL"

    def record(self):
        return {
            "Check": self.check.name,
            "Expected": self.check.expected,
            "Actual": "Missing" if self.actual is None else self.actual,
            "Status": self.status,
        }


def run_checks(database=DATABASE, demo_defect=False):
    """Copy the database into memory for a consistent and isolated run."""
    read_uri = Path(database).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(":memory:")) as snapshot:
        with closing(sqlite3.connect(read_uri, uri=True)) as source:
            source.backup(snapshot)

        if demo_defect:
            cursor = snapshot.execute(
                "UPDATE city_stats SET population = ? WHERE city_name = ? AND state = ?",
                (230_300, "Houston", "Texas"),
            )
            if cursor.rowcount != 1:
                raise ValueError("The demo requires one Houston, Texas record.")

        results = []
        for check in CHECKS:
            row = snapshot.execute(check.sql).fetchone()
            results.append(Result(check, row[0] if row else None))
        return results


def csv_report(results):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=["Check", "Expected", "Actual", "Status"])
    writer.writeheader()
    writer.writerows(result.record() for result in results)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo-defect", action="store_true", help="Simulate a typo in Houston's population.")
    parser.add_argument("--csv", type=Path, metavar="REPORT.csv", help="Save results to a new CSV file.")
    args = parser.parse_args()

    try:
        results = run_checks(demo_defect=args.demo_defect)
        print("CityQuery QA | Yaswanth Rajamaniekam")
        for result in results:
            record = result.record()
            print(f"{result.status:4}  {result.check.name}  (expected {result.check.expected}, actual {record['Actual']})")
        passed = sum(result.status == "PASS" for result in results)
        print(f"{passed}/{len(results)} passed")
        if args.csv:
            with args.csv.open("x", encoding="utf-8-sig", newline="") as report:
                report.write(csv_report(results))
            print(f"Saved {args.csv}")
        return int(passed != len(results))
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f"Could not complete the run: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
