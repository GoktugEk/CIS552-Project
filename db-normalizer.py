import pandas as pd
from pathlib import Path
import os
import hashlib


def make_school_id(name, campus):
    # Generate a short unique ID for each (SchoolName, SchoolCampus)
    base = f"{name.strip()}_{campus.strip()}"
    return "SCH" + hashlib.md5(base.encode()).hexdigest()[:8]


def normalize_and_write(input_csv, out_dir):
    df = pd.read_csv(input_csv, dtype=str, keep_default_na=False)
    # Assign new SchoolID for each (SchoolName, SchoolCampus)
    school_keys = (
        df[["SchoolName", "SchoolCampus"]].drop_duplicates().reset_index(drop=True)
    )
    school_keys["NewSchoolID"] = school_keys.apply(
        lambda row: make_school_id(row["SchoolName"], row["SchoolCampus"]), axis=1
    )
    # Merge new SchoolID into main df
    df = df.merge(school_keys, on=["SchoolName", "SchoolCampus"], how="left")
    # Person
    person = df[["PersonID", "PersonName", "BirthDate"]].drop_duplicates()
    person.to_csv(out_dir / "person.csv", index=False)
    # School (with new SchoolID)
    school = school_keys.rename(columns={"NewSchoolID": "SchoolID"})[
        ["SchoolID", "SchoolName", "SchoolCampus"]
    ]
    school.to_csv(out_dir / "school.csv", index=False)
    # Department (update SchoolID)
    department = (
        df[["DepartmentID", "DepartmentName", "NewSchoolID"]]
        .drop_duplicates()
        .rename(columns={"NewSchoolID": "SchoolID"})
    )
    department.to_csv(out_dir / "department.csv", index=False)
    # Job
    job = df[["JobID", "JobTitle"]].drop_duplicates()
    job.to_csv(out_dir / "job.csv", index=False)
    # Employment (update SchoolID via Department)
    employment = df[
        [
            "PersonID",
            "DepartmentID",
            "JobID",
            "Earnings",
            "EarningsYear",
            "StillWorking",
        ]
    ].drop_duplicates()
    employment.to_csv(out_dir / "employment.csv", index=False)
    # Graduation (PersonID, SchoolID)
    graduation = (
        df[["PersonID", "NewSchoolID"]]
        .drop_duplicates()
        .rename(columns={"NewSchoolID": "SchoolID"})
    )
    graduation.to_csv(out_dir / "graduation.csv", index=False)


def main():
    data_dir = Path("data")
    for csv_file in data_dir.glob("salary_tracker_*.csv"):
        size_tag = csv_file.stem.replace("salary_tracker_", "")
        out_dir = data_dir / f"normalized_{size_tag}"
        os.makedirs(out_dir, exist_ok=True)
        print(f"Normalizing {csv_file} -> {out_dir}")
        normalize_and_write(csv_file, out_dir)
    print("Done.")


if __name__ == "__main__":
    main()
