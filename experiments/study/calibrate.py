"""Reduce UCI Online Retail locally. Store aggregate demand, never customer records."""

import argparse
import hashlib
import json
from pathlib import Path
from io import BytesIO
import zipfile

SHA = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"
ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/orchestration/study"
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"


def aggregate(source):
    import openpyxl

    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
        raise ValueError("UCI archive changed")
    with zipfile.ZipFile(source) as z:
        book = openpyxl.load_workbook(
            BytesIO(z.read("Online Retail.xlsx")), read_only=True, data_only=True
        )
    sheet = book.active
    rows = sheet.iter_rows(values_only=True)
    columns = next(rows)
    assert columns[0] == "InvoiceNo" and columns[4] == "InvoiceDate"
    bills = {}
    count = 0
    for inv, _, _, quantity, at, price, *_ in rows:
        count += 1
        if inv is not None and not str(inv).upper().startswith("C") and quantity > 0 and price > 0:
            bills[inv] = min(bills.get(inv, at), at)
    book.close()
    hourly = [0] * 24
    weekly = [0] * 7
    for dt in bills.values():
        hourly[dt.hour] += 1
        weekly[dt.weekday()] += 1
    if count != 541909 or sum(hourly) != sum(weekly):
        raise ValueError(count)
    return dict(
        source="Chen, D. (2015). Online Retail. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33",
        url=URL,
        license="https://creativecommons.org/licenses/by/4.0/",
        sha256=SHA,
        rows=count,
        accepted_invoices=len(bills),
        start=min(bills.values()).isoformat(),
        end=max(bills.values()).isoformat(),
        hourly=hourly,
        weekday_monday_first=weekly,
        transform="First timestamp of positive-quantity positive-price line per non-cancelled invoice, local clock. No buyer attributes.",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    data = aggregate(ap.parse_args().archive)
    DOCS.mkdir(exist_ok=True, parents=True)
    (DOCS / "calibration.json").write_bytes((json.dumps(data, indent=2) + "\n").encode())
    print(data)
