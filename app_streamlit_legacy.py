import streamlit as st
import pandas as pd
from pathlib import Path
import re

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="Scholarship Eligibility Checker",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Scholarship Eligibility Checker")
st.write("Find scholarships based on your personal and academic details.")

# ---------------------------------
# LOAD SCHOLARSHIP DATA
# ---------------------------------

BASE_DIR = Path(__file__).resolve().parent

def load_scholarship_data(uploaded_file=None):

    if uploaded_file is not None:
        filename = uploaded_file.name.lower()

        if filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
        else:
            df = pd.read_csv(
                uploaded_file,
                sep=None,
                engine="python"
            )

    else:
        possible_files = [
            BASE_DIR / "karnataka_student_scholarship_clean.csv",
            BASE_DIR / "karnataka_student_scholarship_clean.csv.xlsx",
            BASE_DIR / "karnataka_student_scholarship_clean.xlsx"
        ]

        file_path = next(
            (p for p in possible_files if p.exists()),
            None
        )

        if file_path is None:
            raise FileNotFoundError(
                "Scholarship dataset not found. "
                "Upload your CSV or Excel file."
            )

        try:
            if file_path.suffix.lower() == ".xlsx":
                df = pd.read_excel(file_path)
            else:
                df = pd.read_csv(
                    file_path,
                    sep=None,
                    engine="python"
                )
        except Exception:
            # Fallback for files with an incorrect extension
            df = pd.read_csv(
                file_path,
                sep=None,
                engine="python"
            )

    # Fix CSV files loaded as one column
    if len(df.columns) == 1 and "," in str(df.columns[0]):
        if uploaded_file is not None:
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, sep=",")
        else:
            df = pd.read_csv(file_path, sep=",")

    # Clean column names
    df.columns = (
        df.columns.astype(str)
        .str.replace("\ufeff", "", regex=False)
        .str.strip()
    )

    return df


# ---------------------------------
# LOAD DATA AND HANDLE ERRORS
# ---------------------------------

uploaded_file = st.file_uploader(
    "Upload Scholarship CSV or Excel File",
    type=["csv", "xlsx", "xls"]
)

try:
    df = load_scholarship_data(uploaded_file)

    # Normalize column names
    df.columns = [
        re.sub(r"\s+", "_", col.strip()).lower()
        for col in df.columns
    ]

    st.success("Scholarship data loaded successfully!")

    # Required columns
    required_columns = [
        "scholarship_id",
        "scholarship_name",
        "state",
        "category",
        "annual_income_limit",
        "minimum_percentage"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        st.error(
            "Missing required columns: "
            + ", ".join(missing_columns)
        )
        st.write("Available columns:", df.columns.tolist())
        st.stop()

    # Convert numeric columns safely
    df["annual_income_limit"] = pd.to_numeric(
        df["annual_income_limit"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.strip(),
        errors="coerce"
    )

    df["minimum_percentage"] = pd.to_numeric(
        df["minimum_percentage"]
        .astype(str)
        .str.replace("%", "", regex=False)
        .str.strip(),
        errors="coerce"
    )

    # Show dataset information
    with st.expander("View Scholarship Dataset"):
        st.write("Total scholarships:", len(df))
        st.write("Available columns:", df.columns.tolist())
        st.dataframe(df, use_container_width=True)

    # ---------------------------------
    # STUDENT DETAILS
    # ---------------------------------

    st.header("Enter Student Details")

    student_name = st.text_input("Student Name")

    income = st.number_input(
        "Annual Family Income (₹)",
        min_value=0,
        value=100000,
        step=10000
    )

    category = st.selectbox(
        "Category",
        ["SC", "ST", "OBC", "General", "EWS"]
    )

    state = st.text_input(
        "State",
        value="Karnataka"
    )

    percentage = st.number_input(
        "Academic Percentage",
        min_value=0.0,
        max_value=100.0,
        value=85.0,
        step=0.5
    )

    # ---------------------------------
    # ELIGIBILITY FUNCTIONS
    # ---------------------------------

    def normalize(value):
        if pd.isna(value):
            return ""
        return str(value).strip().lower()

    def matches_category(value, student_category):

        value = normalize(value)

        if value in ["", "all", "any", "not specified"]:
            return True

        categories = re.split(r"[,;/|]", value)

        categories = [
            item.strip().upper()
            for item in categories
        ]

        return (
            student_category.upper() in categories
            or "ALL" in categories
            or "ANY" in categories
        )

    def matches_state(value, student_state):

        value = normalize(value)

        if value in [
            "", "all", "all india", "india",
            "all states", "any", "not specified"
        ]:
            return True

        states = re.split(r"[,;/|]", value)

        states = [
            item.strip().lower()
            for item in states
        ]

        return (
            student_state.strip().lower() in states
            or "all india" in states
            or "all" in states
        )

    # ---------------------------------
    # CHECK ELIGIBILITY
    # ---------------------------------

    if st.button("Check Eligibility"):

        if not student_name.strip():
            st.warning("Please enter your name.")

        elif not state.strip():
            st.warning("Please enter your state.")

        else:

            st.subheader("Eligible Scholarships")

            eligible = df[
                (
                    df["category"].apply(
                        lambda x: matches_category(x, category)
                    )
                )
                &
                (
                    df["state"].apply(
                        lambda x: matches_state(x, state)
                    )
                )
                &
                (
                    df["annual_income_limit"].isna()
                    | (df["annual_income_limit"] >= income)
                )
                &
                (
                    df["minimum_percentage"].isna()
                    | (df["minimum_percentage"] <= percentage)
                )
            ].copy()

            if not eligible.empty:

                st.success(
                    f"Congratulations {student_name}! "
                    f"{len(eligible)} matching scholarships found."
                )

                display_columns = [
                    col for col in [
                        "scholarship_id",
                        "scholarship_name",
                        "department",
                        "state",
                        "category",
                        "annual_income_limit",
                        "minimum_percentage",
                        "scholarship_amount",
                        "required_documents",
                        "application_link"
                    ]
                    if col in eligible.columns
                ]

                st.dataframe(
                    eligible[display_columns],
                    use_container_width=True
                )

                # Display application links
                if "application_link" in eligible.columns:

                    st.subheader("Apply for Scholarships")

                    for _, row in eligible.iterrows():

                        scholarship_name = row["scholarship_name"]
                        link = row["application_link"]

                        st.write(f"**{scholarship_name}**")

                        if pd.notna(link) and str(link).strip():
                            st.markdown(
                                f"[Apply Here]({str(link).strip()})"
                            )
                        else:
                            st.info(
                                "Application link not available."
                            )

            else:

                st.warning(
                    "No matching scholarships found. "
                    "Please check your details or try again."
                )

except FileNotFoundError as e:
    st.error(str(e))

except Exception as e:
    st.error(f"Error loading scholarship data: {e}")
    st.write("Please check your dataset and column names.")