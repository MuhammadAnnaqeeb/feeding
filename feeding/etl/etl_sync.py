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