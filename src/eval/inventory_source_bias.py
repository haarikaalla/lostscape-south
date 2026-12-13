"""Summarize source concentration in the private megalith inventory."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    data = pd.read_csv(ROOT / "data" / "private" / "master_inventory_precise.csv")
    megaliths = data[data["class"].eq("megalithic_burial")]
    table = megaliths.groupby(["state", "source"]).size().rename("records").reset_index()
    totals = table.groupby("state")["records"].transform("sum")
    table["state_total"] = totals
    table["source_share"] = table["records"] / totals
    table["interpretation"] = "open-inventory documentation concentration; not archaeological density"
    table.to_csv(ROOT / "results" / "tables" / "megalith_source_bias.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
