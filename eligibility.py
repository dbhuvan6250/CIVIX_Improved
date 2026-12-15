import pandas as pd

# Load cleaned scholarship data
df = pd.read_csv("schemes_clean.csv", encoding="utf-8-sig")

# Take student details
print("===== SCHOLARSHIP ELIGIBILITY CHECKER =====")

state = input("Enter your state: ").strip()
category = input("Enter your category (SC/ST/OBC/General): ").strip()
course = input("Enter your course (Pre-Matric/Post-Matric): ").strip()
income = float(input("Enter annual family income: "))

# Filter scholarships
eligible = df[
    (df["State"].str.lower() == state.lower()) &
    (df["Category"].str.lower() == category.lower()) &
    (df["Course"].str.lower() == course.lower())
]

# Check income eligibility
eligible = eligible[
    (eligible["Annual_Income_Limit"].astype(str).str.lower()
     == "as per notification") |
    (pd.to_numeric(
        eligible["Annual_Income_Limit"],
        errors="coerce"
    ) >= income)
]

# Display results
if len(eligible) > 0:
    print("\n===== MATCHING SCHOLARSHIPS =====")

    for _, row in eligible.iterrows():
        print("\nScholarship Name:", row["Scholarship_Name"])
        print("Department:", row["Department"])
        print("Course:", row["Course"])
        print("Application Link:", row["Application_Link"])

else:
    print("\nNo matching scholarships found.")