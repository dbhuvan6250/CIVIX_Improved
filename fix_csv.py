import csv

input_file = "schemes.csv"
output_file = "schemes_fixed.csv"

with open(input_file, "r", encoding="utf-8-sig") as f:
    lines = f.readlines()

with open(output_file, "w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)

    for line in lines:
        line = line.strip()

        # Remove the extra quotes around the entire row
        if line.startswith('"') and line.endswith('"'):
            line = line[1:-1]

        row = next(csv.reader([line]))
        writer.writerow(row)

print("CSV file fixed successfully!")