import mysql.connector
import sys
import getpass
import time
import json
from typing import List, Dict

queriesEnglish = [
    """
    Query Description 1:

    List the unique PersonNames along with their BirthDates.

    Query Description 2:

    List the unique PersonNames of people who are currently actively working,
    along with the School Name and School Campus they are working at.

    Query Description 3:

    Show the names and job titles of all Assistant Professors (job title)
    currently working at University of Massachusetts Dartmouth.

    Query Description 4:

    Show how many people are working at each Campus currently
    (most recent year, actively working).

    Query Description 5:

    Show the total earnings of each unique person along with their
    person names across all years.
    """
]

# SQL queries for plain denormalized database.
queriesPlainDB = [
    """
    SELECT DISTINCT PersonName, BirthDate
    FROM salary_data;
    """,
    """
    SELECT DISTINCT S.PersonName, S.SchoolName, S.SchoolCampus
    FROM salary_data S
    WHERE stillWorking = "yes";
    """,
    """
    SELECT PersonName, JobTitle
    FROM salary_data
    WHERE JobTitle = "Professor" 
    AND SchoolName = "University of Massachusetts"
    AND SchoolCampus = "Dartmouth"
    AND stillWorking = "yes";
    """,
    """
    SELECT SchoolCampus, COUNT(DISTINCT PersonName) AS NumPeople
    FROM  salary_data
    WHERE stillWorking = "yes"
    GROUP BY SchoolCampus;
    """,
    """
    SELECT PersonName, SUM(Earnings) AS TotalEarnings
    FROM salary_data
    GROUP BY PersonName;
    """,
]

# SQL queries for normalized database (placeholders, update as needed)
queriesNormalizedDB = [
    """
    -- Query 1: List the unique PersonNames along with their BirthDates.
    SELECT DISTINCT p.PersonName, p.BirthDate
    FROM person p;
    """,
    """
    -- Query 2: List the unique PersonNames of people who are currently actively working, along with the School Name and School Campus they are working at.
    SELECT DISTINCT p.PersonName, s.SchoolName, s.SchoolCampus
    FROM employment e
    JOIN person p ON e.PersonID = p.PersonID
    JOIN graduation g ON e.PersonID = g.PersonID
    JOIN school s ON g.SchoolID = s.SchoolID
    WHERE e.stillWorking = 'yes';
    """,
    """
    -- Query 3: Show the names and job titles of all Assistant Professors (job title) currently working at University of Massachusetts Dartmouth.
    SELECT p.PersonName, j.JobTitle
    FROM employment e
    JOIN person p ON e.PersonID = p.PersonID
    JOIN job j ON e.JobID = j.JobID
    JOIN graduation g ON e.PersonID = g.PersonID
    JOIN school s ON g.SchoolID = s.SchoolID
    WHERE j.JobTitle = 'Professor'
      AND s.SchoolName = 'University of Massachusetts'
      AND s.SchoolCampus = 'Dartmouth'
      AND e.stillWorking = 'yes';
    """,
    """
    -- Query 4: Show how many people are working at each Campus currently (most recent year, actively working).
    SELECT s.SchoolCampus, COUNT(DISTINCT e.PersonID) AS NumPeople
    FROM employment e
    JOIN graduation g ON e.PersonID = g.PersonID
    JOIN school s ON g.SchoolID = s.SchoolID
    WHERE e.stillWorking = 'yes'
    GROUP BY s.SchoolCampus;
    """,
    """
    -- Query 5: Show the total earnings of each unique person along with their person names across all years.
    SELECT p.PersonName, SUM(e.Earnings) AS TotalEarnings
    FROM employment e
    JOIN person p ON e.PersonID = p.PersonID
    GROUP BY p.PersonName;
    """,
]

db_names = [
    "CIS552_100MB",
    "CIS552_10MB",
    "CIS552_1MB",
    "CIS552_plain_100MB",
    "CIS552_plain_10MB",
    "CIS552_plain_1MB",
]


def processQueries(queries: List[str], cursor, db_name: str, label: str) -> Dict:
    """Function to process and time queries against the database and return metrics."""
    results_summary = {
        "label": label,
        "query_times": [],
        "num_results": [],
        "sample_results": [],
        "queries": queries,
        "db_name": db_name,
    }
    for i, query in enumerate(queries):
        print(f"Executing Query {i + 1} on {label} DB...")
        start_time = time.time()
        cursor.execute(f"USE {db_name};")
        cursor.execute(query)
        results = cursor.fetchall()
        end_time = time.time()
        duration = end_time - start_time
        results_summary["query_times"].append(duration)
        results_summary["num_results"].append(len(results))
        results_summary["sample_results"].append(results[:5])
        print(f"Query {i + 1} executed in {duration:.4f} seconds.")
        print(f"Number of results: {len(results)}\n")
        print("Sample results (up to 5 rows):")
        for row in results[:5]:
            print(row)
        print("\n" + "-" * 40 + "\n")
    return results_summary


def save_metrics(metrics: Dict, filename: str):
    """Save metrics dictionary as a JSON file."""
    with open(filename, "w") as f:
        json.dump(metrics, f, indent=2, default=str)
    print(f"Metrics saved to {filename}")


def run_benchmarks():
    host = input("MySQL host (default: localhost): ") or "localhost"
    user = input("MySQL user: (default: root) ") or "root"
    password = getpass.getpass(
        "MySQL password: (default: rootadmin123)"
        ) or "rootadmin123"
    conn = mysql.connector.connect(host=host, user=user, password=password)
    cursor = conn.cursor()
    for db_name in db_names:
        if "plain" in db_name:
            queries = queriesPlainDB
            label = "denormalized"
        else:
            queries = queriesNormalizedDB
            label = "normalized"
        print(f"\n--- Benchmarking {db_name} ({label}) ---\n")
        metrics = processQueries(queries, cursor, db_name.strip(), label=label)
        json_filename = f"benchmark_metrics_{db_name.strip()}.json"
        save_metrics(metrics, json_filename)
    cursor.close()
    conn.close()


def main():
    print("Database Benchmarking Script")
    print("1. Run Benchmarks and Save Metrics")
    print("2. Exit")
    choice = input("Select an option: ")
    if choice == "1":
        run_benchmarks()
    else:
        print("Exiting.")


if __name__ == "__main__":
    main()
