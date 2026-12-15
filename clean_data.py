import pandas as pd
import csv

input_file = "schemes_fixed.csv"
output_file = "schemes_clean.csv"

# Read CSV while handling irregular rows
df = pd.read_csv(
    input_file,
    encoding="utf-8-sig",
    engine="python",
    on_bad_lines="warn"
)

# Clean column names
df.columns = df.columns.str.strip()

# Clean text values
for col in df.select_dtypes(include="object").columns:
    df[col] = df[col].str.strip()

# Remove duplicate scholarships
df = df.drop_duplicates(subset=["Scholarship_ID"])

# Replace missing values
df = df.fillna("Not specified")

# Save cleaned file
df.to_csv(output_file, index=False, encoding="utf-8-sig")

print("Data cleaning completed!")
print("Total scholarships:", len(df))
print("Columns:", df.columns.tolist())
print(df.head())