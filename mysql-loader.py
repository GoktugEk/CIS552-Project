#!/usr/bin/env python3
import mysql.connector
import pandas as pd
import sys
import getpass
from pathlib import Path
import re
import argparse


def sanitize_col(name):
    name = name.strip()
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"[^0-9a-zA-Z_]", "", name)
    if re.match(r"^[0-9]", name):
        name = "_" + name
    return name or "col"


def mysql_type_from_dtype(dtype, max_len=255):
    if pd.api.types.is_bool_dtype(dtype):
        return "TINYINT(1)"
    if pd.api.types.is_integer_dtype(dtype):
        return "BIGINT"
    if pd.api.types.is_float_dtype(dtype):
        return "DOUBLE"
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "DATE"
    if pd.api.types.is_object_dtype(dtype):
        # fallback: use VARCHAR with max observed length
        if max_len > 255:
            return "TEXT"
        return f"VARCHAR({max_len if max_len > 0 else 64})"
    return "TEXT"


def get_normalized_dirs():
    data_dir = Path("data")
    return sorted(
        [
            d
            for d in data_dir.iterdir()
            if d.is_dir() and d.name.startswith("normalized_")
        ]
    )


def get_table_order():
    # Order for FK constraints (school, person must come before graduation)
    return ["school", "person", "department", "job", "graduation", "employment"]


def get_schema_defs():
    # Table: (columns, PK, FKs)
    return {
        "person": (["PersonID", "PersonName", "BirthDate"], ["PersonID"], []),
        "school": (["SchoolID", "SchoolName", "SchoolCampus"], ["SchoolID"], []),
        "department": (
            ["DepartmentID", "DepartmentName", "SchoolID"],
            ["DepartmentID"],
            [("SchoolID", "school", "SchoolID")],
        ),
        "job": (["JobID", "JobTitle"], ["JobID"], []),
        "graduation": (
            ["PersonID", "SchoolID"],
            ["PersonID", "SchoolID"],
            [
                ("PersonID", "person", "PersonID"),
                ("SchoolID", "school", "SchoolID"),
            ],
        ),
        "employment": (
            [
                "PersonID",
                "DepartmentID",
                "JobID",
                "Earnings",
                "EarningsYear",
                "StillWorking",
            ],
            ["PersonID", "DepartmentID", "JobID", "EarningsYear"],
            [
                ("PersonID", "person", "PersonID"),
                ("DepartmentID", "department", "DepartmentID"),
                ("JobID", "job", "JobID"),
            ],
        ),
    }


def infer_types_and_maxlens(df):
    types = []
    max_lens = []
    for c in df.columns:
        if pd.api.types.is_object_dtype(df[c]):
            max_len = df[c].astype(str).map(len).max()
        else:
            max_len = 0
        max_lens.append(max_len)
        types.append(mysql_type_from_dtype(df[c].dtype, max_len))
    return types, max_lens


def table_exists(cursor, table_name):
    cursor.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = %s",
        (table_name,),
    )
    return cursor.fetchone()[0] > 0


def create_table(cursor, table, df, pk_cols, fk_defs):
    cols = [sanitize_col(c) for c in df.columns]
    types, max_lens = infer_types_and_maxlens(df)
    pk_set = set(sanitize_col(p) for p in pk_cols)
    col_defs = []
    for c, t in zip(cols, types):
        if c in pk_set:
            col_defs.append(f"`{c}` {t} NOT NULL")
        else:
            col_defs.append(f"`{c}` {t} NULL")
    pk = (
        f", PRIMARY KEY ({', '.join('`'+sanitize_col(p)+'`' for p in pk_cols)})"
        if pk_cols
        else ""
    )
    fk = ""
    for fk_col, ref_table, ref_col in fk_defs:
        fk += f", FOREIGN KEY (`{sanitize_col(fk_col)}`) REFERENCES `{ref_table}`(`{sanitize_col(ref_col)}`)"
    col_defs_str = ",\n  ".join(col_defs)
    create_sql = (
        f"CREATE TABLE IF NOT EXISTS `{table}` (\n  "
        f"{col_defs_str}{pk}{fk}\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;"
    )
    cursor.execute(create_sql)


def insert_table(cursor, cnx, table, df, pk_cols=None):
    if table_exists(cursor, table):
        print(f"Table {table} already exists, truncating before insert.")
        cursor.execute(f"TRUNCATE TABLE `{table}`;")
    cols = [sanitize_col(c) for c in df.columns]
    # Drop duplicates by PK columns if provided
    if pk_cols:
        pk_cols_sanitized = [sanitize_col(c) for c in pk_cols]
        df = df.drop_duplicates(subset=pk_cols_sanitized)
    placeholders = ",".join(["%s"] * len(cols))
    insert_sql = f"INSERT INTO `{table}` ({', '.join('`'+c+'`' for c in cols)}) VALUES ({placeholders})"
    batch_size = 1000
    rows = df.values.tolist()
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        cursor.executemany(insert_sql, batch)
        cnx.commit()
    # Print number of inserted rows
    if pk_cols:
        print(f"Inserted {len(df)} rows into {table}.")
    else:
        print(f"Inserted {len(df)} rows into {table}.")


def find_bulk_csvs():
    data_dir = Path("data")
    return sorted(data_dir.glob("salary_tracker_*.csv"))


def load_bulk_csv(cursor, cnx, csv_path):
    table_name = "salary_data"
    if table_exists(cursor, table_name):
        print(f"Table {table_name} already exists, skipping insert.")
        return
    print(f"Loading bulk CSV: {csv_path}")
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    cols = [sanitize_col(c) for c in df.columns]
    max_lens = [
        df[c].astype(str).map(len).max() if pd.api.types.is_object_dtype(df[c]) else 0
        for c in df.columns
    ]
    types = [
        mysql_type_from_dtype(df[c].dtype, max_len)
        for c, max_len in zip(df.columns, max_lens)
    ]
    table_name = "salary_data"
    col_defs = [f"`{name}` {typ} NULL" for name, typ in zip(cols, types)]
    create_sql = (
        f"CREATE TABLE IF NOT EXISTS `{table_name}` (\n  "
        + ",\n  ".join(col_defs)
        + "\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;"
    )
    cursor.execute(create_sql)
    placeholders = ",".join(["%s"] * len(cols))
    insert_sql = f"INSERT INTO `{table_name}` ({', '.join('`'+c+'`' for c in cols)}) VALUES ({placeholders})"
    batch_size = 1000
    rows = df.values.tolist()
    total = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        cursor.executemany(insert_sql, batch)
        cnx.commit()
        total += len(batch)
        print(f"Inserted {total} rows...")
    print(f"Done. Inserted {total} rows into `{table_name}`.")


def main():
    parser = argparse.ArgumentParser(
        description="MySQL Loader for normalized and bulk CSVs."
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Load all normalized and bulk CSVs without prompting",
    )
    args = parser.parse_args()

    print(
        "MySQL Loader — load either a normalized dataset (multiple tables) or a bulk CSV (single table).\n"
    )
    host = input("MySQL host [localhost]: ").strip() or "localhost"
    user = input("MySQL user [root]: ").strip() or "root"
    password = getpass.getpass("MySQL password: ")

    norm_dirs = get_normalized_dirs()
    bulk_csvs = find_bulk_csvs()

    # connect without database
    try:
        cnx = mysql.connector.connect(host=host, user=user, password=password)
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL: {err}")
        sys.exit(1)
    cursor = cnx.cursor()

    if args.all:
        # Load all normalized datasets
        for chosen_dir in norm_dirs:
            db_name = f"CIS552_{chosen_dir.name.split('_')[-1].upper()}"
            try:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                print(f"Using database {db_name}")
                cnx.database = db_name
            except mysql.connector.Error as err:
                print(f"Failed creating database: {err}")
                continue
            schema_defs = get_schema_defs()
            for table in get_table_order():
                csv_path = chosen_dir / f"{table}.csv"
                if not csv_path.exists():
                    print(f"Missing {csv_path}, skipping.")
                    continue
                print(f"Loading {csv_path} ...")
                df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
                pk_cols, fk_defs = schema_defs[table][1], schema_defs[table][2]
                create_table(cursor, table, df, pk_cols, fk_defs)
                insert_table(cursor, cnx, table, df, pk_cols)
            print(f"Done. All tables loaded into `{db_name}`.")
        # Load all bulk CSVs
        for csv_path in bulk_csvs:
            db_name = f"CIS552_plain_{csv_path.stem.split('_')[-1].upper()}"
            try:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                print(f"Using database {db_name}")
                cnx.database = db_name
            except mysql.connector.Error as err:
                print(f"Failed creating database: {err}")
                continue
            load_bulk_csv(cursor, cnx, csv_path)
        cursor.close()
        cnx.close()
        print("All normalized and bulk CSVs loaded.")
        return

    # List options
    options = []
    if norm_dirs:
        options.append("Load normalized dataset (multiple tables)")
    if bulk_csvs:
        options.append("Load bulk CSV (single table)")
    if not options:
        print(
            "No data found in data/. Run db-normalizer.py or add a salary_tracker_*.csv file."
        )
        sys.exit(1)
    print("Available load options:")
    for i, opt in enumerate(options):
        print(f"  {i+1}. {opt}")
    opt_idx = input(f"Select option [1-{len(options)}]: ").strip()
    opt_idx = (
        int(opt_idx) - 1
        if opt_idx.isdigit() and 1 <= int(opt_idx) <= len(options)
        else 0
    )

    if options[opt_idx].startswith("Load normalized"):
        print("Available normalized datasets:")
        for i, d in enumerate(norm_dirs):
            print(f"  {i+1}. {d.name}")
        idx = input(f"Select dataset to load [1-{len(norm_dirs)}]: ").strip()
        idx = int(idx) - 1 if idx.isdigit() and 1 <= int(idx) <= len(norm_dirs) else 0
        chosen_dir = norm_dirs[idx]
        db_name = f"CIS552_{chosen_dir.name.split('_')[-1].upper()}"
        try:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            print(f"Using database {db_name}")
            cnx.database = db_name
        except mysql.connector.Error as err:
            print(f"Failed creating database: {err}")
            cursor.close()
            cnx.close()
            sys.exit(1)
        schema_defs = get_schema_defs()
        for table in get_table_order():
            csv_path = chosen_dir / f"{table}.csv"
            if not csv_path.exists():
                print(f"Missing {csv_path}, skipping.")
                continue
            print(f"Loading {csv_path} ...")
            df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
            pk_cols, fk_defs = schema_defs[table][1], schema_defs[table][2]
            create_table(cursor, table, df, pk_cols, fk_defs)
            insert_table(cursor, cnx, table, df, pk_cols)
            print(
                f"Inserted {len(df.drop_duplicates(subset=[sanitize_col(c) for c in pk_cols]))} rows into {table}."
            )
        print(f"Done. All tables loaded into `{db_name}`.")
    else:
        print("Available bulk CSVs:")
        for i, f in enumerate(bulk_csvs):
            print(f"  {i+1}. {f.name}")
        idx = input(f"Select CSV to load [1-{len(bulk_csvs)}]: ").strip()
        idx = int(idx) - 1 if idx.isdigit() and 1 <= int(idx) <= len(bulk_csvs) else 0
        csv_path = bulk_csvs[idx]
        db_name = f"CIS552_plain_{csv_path.stem.split('_')[-1].upper()}"
        try:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            print(f"Using database {db_name}")
            cnx.database = db_name
        except mysql.connector.Error as err:
            print(f"Failed creating database: {err}")
            cursor.close()
            cnx.close()
            sys.exit(1)
        load_bulk_csv(cursor, cnx, csv_path)
    cursor.close()
    cnx.close()


if __name__ == "__main__":
    main()
