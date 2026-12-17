"""Load NIFTY option rows from NSE F&O bhavcopy CSV files into SQLite."""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DB = ROOT / "data" / "options.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS options (
    trade_date    TEXT NOT NULL,
    expiry        TEXT NOT NULL,
    strike        REAL NOT NULL,
    option_type   TEXT NOT NULL CHECK (option_type IN ('CE', 'PE')),
    close         REAL,
    settle        REAL,
    underlying    REAL,
    volume        INTEGER,
    open_interest INTEGER,
    lot_size      INTEGER,
    PRIMARY KEY (trade_date, expiry, strike, option_type)
)
"""


def read_rows(path):
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            # IDO = index option
            if r["TckrSymb"] == "NIFTY" and r["FinInstrmTp"] == "IDO":
                yield (
                    r["TradDt"], r["XpryDt"], float(r["StrkPric"]), r["OptnTp"],
                    float(r["ClsPric"]), float(r["SttlmPric"]),
                    float(r["UndrlygPric"]), int(r["TtlTradgVol"]),
                    int(r["OpnIntrst"]), int(r["NewBrdLotQty"]),
                )


def main():
    files = sorted(DATA.glob("BhavCopy_NSE_FO_*.csv"))
    if not files:
        print(f"No bhavcopy files found in {DATA}")
        return

    con = sqlite3.connect(DB)
    con.execute(SCHEMA)
    for path in files:
        with con:  # one transaction per file
            # The primary key makes re-loading a day harmless.
            con.executemany(
                "INSERT OR REPLACE INTO options VALUES (?,?,?,?,?,?,?,?,?,?)",
                read_rows(path),
            )

    query = """
        SELECT trade_date, COUNT(*), SUM(volume > 0), MAX(underlying)
        FROM options GROUP BY trade_date ORDER BY trade_date
    """
    print(f"{'date':12} {'rows':>6} {'traded':>7} {'NIFTY':>10}")
    for date, rows, traded, nifty in con.execute(query):
        print(f"{date:12} {rows:6} {traded:7} {nifty:10.2f}")
    con.close()


if __name__ == "__main__":
    main()
