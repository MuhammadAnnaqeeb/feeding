#!/usr/bin/env python3
"""Import employee data from CSV files."""
import csv
import psycopg2

def import_employees_from_csv(csv_path, employee_type):
    """Import employees from CSV file."""
    conn = psycopg2.connect(dbname='feeding', user='odoo')
    cur = conn.cursor()
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cur.execute("""
                INSERT INTO feeding_employee 
                    (badge_number, person_name, national_id, employee_type, active )
                VALUES (%s, %s, %s, %s, true)
                ON CONFLICT (badge_number, hospital_sector_id) DO UPDATE SET
                    person_name = EXCLUDED.person_name,
                    national_id = EXCLUDED.national_id
            """, (row['badge_number'], row['person_name'], 
                  row.get('national_id'), employee_type))
    
    conn.commit()
    cur.close()
    conn.close()

# Import daily employees
import_employees_from_csv(
    './SQLQueriesForFeed/EmployeesData/data_of_daily_employees_cleaned.csv',
    'daily'
)

# Import primary employees
import_employees_from_csv(
    './SQLQueriesForFeed/EmployeesData/data_of_primary_employees.csv',
    'primary'
)