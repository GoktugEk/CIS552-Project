import mysql.connector
from getpass import getpass

# Prompt for MySQL credentials
user = input("Enter MySQL username (default: root): ") or "root"
password = getpass("Enter MySQL password: ")
host = "localhost"

try:
    # Connect to MySQL server
    conn = mysql.connector.connect(host=host, user=user, password=password)
    cursor = conn.cursor()

    # Find all databases with 'CIS552' in the name
    cursor.execute("SHOW DATABASES;")
    dbs = [db[0] for db in cursor.fetchall() if "CIS552" in db[0] or "cis552" in db[0]]

    if not dbs:
        print("No databases found with 'CIS552' in the name.")
    else:
        for db in dbs:
            print(f"Dropping database: {db}")
            cursor.execute(f"DROP DATABASE `{db}`;")
        print("Cleanup complete.")

    cursor.close()
    conn.close()
except mysql.connector.Error as err:
    print(f"Error: {err}")
