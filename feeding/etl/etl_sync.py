#!/usr/bin/env python3
"""
ETL Sync Script: Sync data from FDW foreign tables to Odoo-managed tables.
Run periodically via cron.

Fixed to handle duplicate keys in source data by using DISTINCT.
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
# Format: source_table: (target_table, primary_key, columns, use_distinct, group_by_for_dedup)
# default_values: dict of column->value to set for columns not in source (e.g., active=TRUE for Odoo visibility)
TABLE_MAPPINGS = {
    'fingerprint_logs': {
        'target': 'feeding_fingerprint_log',
        'pk': 'id',
        'columns': ['hospital_id', 'badge_number', 'person_name', 'check_time', 
                   'check_type', 'device_sn', 'created_at', 'verify_code'],
        'distinct': False,
        'dedup_query': None,
        'default_values': {},
    },
    'hospitals': {
        'target': 'feeding_hospital_sector',
        'pk': 'id',
        'columns': ['hospital_name_en', 'hospital_name_ar', 'database_name', 'created_at'],
        'distinct': False,
        'dedup_query': None,
        # IMPORTANT: active must be TRUE for records to be visible in Odoo
        'default_values': {'active': 'TRUE'},
    },
    'user_info': {
        'target': 'feeding_employee',
        'pk': 'badge_number',
        'columns': ['person_name', 'national_id'],
        'distinct': True,
        # Handle duplicates by taking the first record with non-null national_id
        'dedup_query': """
            SELECT DISTINCT ON (badge_number) 
                badge_number, person_name, national_id, TRUE AS active
            FROM user_info
            ORDER BY badge_number, 
                     (CASE WHEN national_id IS NOT NULL THEN 0 ELSE 1 END),
                     person_name
        """,
        # IMPORTANT: active must be TRUE for records to be visible in Odoo
        'default_values': {'active': 'TRUE'},
    },
}


def sync_table(conn, source_table, config):
    """Sync a single table from FDW to Odoo."""
    target_table = config['target']
    pk = config['pk']
    columns = config['columns']
    dedup_query = config.get('dedup_query')
    default_values = config.get('default_values', {})
    
    with conn.cursor() as cur:
        # Get count for logging
        cur.execute(f"SELECT COUNT(*) FROM {source_table}")
        source_count = cur.fetchone()[0]
        
        cur.execute(f"SELECT COUNT(*) FROM {target_table}")
        target_count = cur.fetchone()[0]
        
        logger.info(f"{source_table}: {source_count} rows -> {target_table}: {target_count} rows")
        
        # Build column strings - include default value columns
        all_columns = columns + list(default_values.keys())
        cols_str = ', '.join(all_columns)
        
        # Build update set - update all columns including defaults
        update_set = ', '.join([f'{c} = EXCLUDED.{c}' for c in all_columns])
        
        # Build select columns - use default values for columns not in source
        # Build select columns - use default values for columns not in source
        select_cols = []
        for col in columns:
            if col == 'person_name':
                 # Apply encoding fix for person_name
                 # Use WIN1256 (CP1256) -> UTF8 conversion
                 select_cols.append("CASE WHEN person_name IS NOT NULL THEN convert_from(convert_to(person_name, 'WIN1256'), 'UTF8') ELSE person_name END")
            else:
                 select_cols.append(col)

        if default_values:
            select_cols.extend([f'{v} AS {k}' for k, v in default_values.items()])
            
        select_cols_str = ', '.join(select_cols)
        
        if dedup_query:
            # Use custom dedup query for tables with duplicates
            # Note: dedup_query should include default columns like 'TRUE AS active'
            upsert_sql = f"""
                INSERT INTO {target_table} ({pk}, {cols_str})
                {dedup_query}
                ON CONFLICT ({pk}) DO UPDATE SET {update_set}
            """
        else:
            # Standard upsert with default values
            upsert_sql = f"""
                INSERT INTO {target_table} ({pk}, {cols_str})
                SELECT {pk}, {select_cols_str} FROM {source_table}
                ON CONFLICT ({pk}) DO UPDATE SET {update_set}
            """
        
        cur.execute(upsert_sql)
        synced = cur.rowcount
        logger.info(f"Synced {synced} rows to {target_table}")


def run_sync():
    """Run full ETL sync."""
    logger.info(f"Starting ETL sync at {datetime.now()}")
    
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    
    try:
        for source_table, config in TABLE_MAPPINGS.items():
            sync_table(conn, source_table, config)
        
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