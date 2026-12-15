import csv

with open("schemes_fixed.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    print("COLUMN NAMES:")
    print(reader.fieldnames)

    print("\nFIRST TWO RECORDS:")
    for row in list(reader)[:2]:
        print(row)