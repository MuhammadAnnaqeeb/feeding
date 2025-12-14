# ETL Strategy Documentation

## Overview

This document outlines approaches for syncing data from MSSQL to PostgreSQL/Odoo, prioritizing safety with backup and rollback procedures.

---

## Recommended Approach: FDW + Python Sync (Safest)

The safest approach keeps FDW foreign tables alongside Odoo-managed tables and uses Python scripts for incremental sync.

### Architecture

```
MSSQL Database
     │
     ▼ (tds_fdw)
PostgreSQL Foreign Tables (READ-ONLY)
     │
     ▼ (Python Sync Script)
Odoo-Managed Tables
     │
     ▼
feeding.employee, feeding.fingerprint.log, etc.
```

### Pros
- **Safe**: Original data never modified
- **Rollback**: Can revert to FDW-only at any time
- **Incremental**: Only sync changed records
- **Auditable**: Track what was synced and when

### Cons
- More complex architecture
- Requires running sync script periodically
- Two copies of data in PostgreSQL

---

## Backup Procedures

### Before Any ETL Run

```bash
#!/bin/bash
# backup_before_etl.sh

DB_NAME="feeding"
BACKUP_DIR="/var/backups/odoo"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Full database backup
pg_dump -Fc "$DB_NAME" > "$BACKUP_DIR/feeding_full_$TIMESTAMP.dump"

# Table-specific backups (faster to restore)
pg_dump -Fc -t feeding_employee "$DB_NAME" > "$BACKUP_DIR/feeding_employee_$TIMESTAMP.dump"
pg_dump -Fc -t feeding_fingerprint_log "$DB_NAME" > "$BACKUP_DIR/feeding_fingerprint_log_$TIMESTAMP.dump"
pg_dump -Fc -t feeding_hospital "$DB_NAME" > "$BACKUP_DIR/feeding_hospital_$TIMESTAMP.dump"
pg_dump -Fc -t feeding_sector "$DB_NAME" > "$BACKUP_DIR/feeding_sector_$TIMESTAMP.dump"
pg_dump -Fc -t feeding_hospital_sector "$DB_NAME" > "$BACKUP_DIR/feeding_hospital_sector_$TIMESTAMP.dump"

echo "Backup complete: $TIMESTAMP"
echo "Files in: $BACKUP_DIR"
```

---

## Rollback Procedures

### Restore from Backup

```bash
#!/bin/bash
# rollback_etl.sh

DB_NAME="feeding"
BACKUP_FILE="$1"

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: ./rollback_etl.sh /path/to/backup.dump"
    exit 1
fi

# Stop Odoo first if running
sudo systemctl is-active --quiet odoo && sudo systemctl stop odoo

# Restore specific table (preserves other data)
pg_restore -d "$DB_NAME" --clean --if-exists -t feeding_employee "$BACKUP_FILE"
pg_restore -d "$DB_NAME" --clean --if-exists -t feeding_fingerprint_log "$BACKUP_FILE"
pg_restore -d "$DB_NAME" --clean --if-exists -t feeding_hospital "$BACKUP_FILE"
pg_restore -d "$DB_NAME" --clean --if-exists -t feeding_sector "$BACKUP_FILE"
pg_restore -d "$DB_NAME" --clean --if-exists -t feeding_hospital_sector "$BACKUP_FILE"

# Or full database restore
# dropdb "$DB_NAME"
# createdb "$DB_NAME"
# pg_restore -d "$DB_NAME" "$BACKUP_FILE"

# Restart Odoo if stopped
sudo systemctl is-inactive --quiet odoo && sudo systemctl start odoo

echo "Restore complete"
```

---

## ETL Sync Script (Python)

Save as `scripts/etl_sync.py`:

```python
#!/usr/bin/env python3
"""
ETL Sync Script: Sync data from FDW foreign tables to Odoo-managed tables.
Run periodically via cron.
"""
import psycopg2
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_CONFIG = {
    'dbname': 'feeding',
    'user': 'postgres',
    'password': 'postgres',
    'host': 'localhost',
}

# Foreign table -> Odoo table mapping
TABLE_MAPPINGS = {
    # FDW table: (Odoo table, primary key, columns to sync)
    'fingerprint_logs': (
        'feeding_fingerprint_log',
        'id',
        ['hospital_id', 'badge_number', 'person_name', 'check_time', 
         'check_type', 'device_sn', 'national_id', 'created_at']
    ),
    'hospitals': (
        'feeding_hospital_sector',
        'id',
        ['hospital_name_en', 'hospital_name_ar', 'database_name', 'created_at']
    ),
    'user_info': (
        'feeding_employee',
        'id',
        ['person_name', 'national_id', 'badge_number']
    ),
}


def sync_table(conn, fdw_table, odoo_table, pk, columns):
    """Sync a single table from FDW to Odoo."""
    with conn.cursor() as cur:
        # Get count for logging
        # this will retrieve the whole table from mssql due to limitation in tds_fdw
        cur.execute(f"SELECT COUNT(*) FROM {fdw_table}") 
        fdw_count = cur.fetchone()[0]
        
        cur.execute(f"SELECT COUNT(*) FROM {odoo_table}")
        odoo_count = cur.fetchone()[0]
        
        logger.info(f"{fdw_table}: {fdw_count} rows -> {odoo_table}: {odoo_count} rows")
        
        # Upsert: Insert or update based on primary key
        cols_str = ', '.join(columns)
        placeholders = ', '.join([f'%({c})s' for c in columns])
        update_set = ', '.join([f'{c} = EXCLUDED.{c}' for c in columns])
        
        upsert_sql = f"""
            INSERT INTO {odoo_table} ({pk}, {cols_str})
            SELECT {pk}, {cols_str} FROM {fdw_table}
            ON CONFLICT ({pk}) DO UPDATE SET {update_set}
        """
        
        cur.execute(upsert_sql)
        synced = cur.rowcount
        logger.info(f"Synced {synced} rows to {odoo_table}")


def run_sync():
    """Run full ETL sync."""
    logger.info(f"Starting ETL sync at {datetime.now()}")
    
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    
    try:
        for fdw_table, (odoo_table, pk, columns) in TABLE_MAPPINGS.items():
            sync_table(conn, fdw_table, odoo_table, pk, columns)
        
        conn.commit()
        logger.info("ETL sync complete - committed")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"ETL sync failed - rolled back: {e}")
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    run_sync()
```

---

## Alternative Approaches

### pgloader

**Pros**: Fast bulk loading, handles type conversions
**Cons**: Less control, harder to do incremental

```bash
# Example pgloader command
pgloader mssql://user:pass@mssql-server/db \
         postgresql://odoo:pass@localhost/feeding
```

### pymssql Direct

**Pros**: No FDW dependency, direct Python control, less network overhead than FDW because FDW retrieves the whole table from mssql when using count or limit
**Cons**: More code to write

```python
import pymssql
import psycopg2

# Connect to MSSQL directly
mssql_conn = pymssql.connect(server='mssql-server', user='user', 
                               password='pass', database='db')

# Connect to PostgreSQL
pg_conn = psycopg2.connect(dbname='feeding', user='odoo')

# Fetch and insert data
# ...
```

---

## Cron Schedule

Add to crontab for regular sync:

```cron
# Sync fingerprint logs every day at 10:30 am
30 10 * * * /opt/odoo/scripts/etl_sync.py >> /var/log/etl_sync.log 2>&1

# Full backup before daily sync at 10:00 am
0 10 * * * /opt/odoo/scripts/backup_before_etl.sh

# Reset monthly excuse counters on 1st of month
0 0 1 * * psql feeding -c "UPDATE feeding_employee SET monthly_excuses_used = 0"
```

---

## CSV Data Import

For employee data from CSV files:

```python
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
```

---

## Summary

| Approach | Safety | Speed | Complexity | Recommended For |
|----------|--------|-------|------------|-----------------|
| FDW + Python Sync | ⭐⭐⭐ High | Low | Medium | Production |
| pgloader | ⭐⭐ Medium | High | Low | Bulk migration |
| pymssql Direct | ⭐⭐ Medium | High | High | Custom needs |
| CSV Import | ⭐⭐⭐ High | Medium | Low | One-time data |

**Recommendation**: Use **FDW + Python Sync** for ongoing operations with CSV import for initial employee data.
