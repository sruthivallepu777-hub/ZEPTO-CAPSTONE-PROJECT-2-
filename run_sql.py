import sqlite3, sys, glob, os
import pandas as pd

def main(sql_path, out_csv=None):
    """Load CSVs into SQLite, run a SQL file, and optionally write CSV."""
    con = sqlite3.connect(":memory:")
    for f in glob.glob("data/*.csv") + glob.glob("outputs/*.csv"):
        pd.read_csv(f).to_sql(os.path.splitext(os.path.basename(f))[0], con, index=False)
    out = pd.read_sql_query(open(sql_path).read(), con)
    if out_csv:
        os.makedirs(os.path.dirname(out_csv) or ".", exist_ok=True)
        out.to_csv(out_csv, index=False)
    print(out.to_string(index=False, max_rows=40))

if __name__ == "__main__":
    main(*sys.argv[1:])
