#!/usr/bin/env python3

import psycopg2
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

DB_CONFIG = {
    'dbname': 'feeding',
    'user': 'postgres',
    'password': 'postgres',
    'host': 'localhost',
}

def fix_text(text):
    """
    Attempt to fix Mojibake (UTF-8 bytes interpreted as CP1256).
    """
    if not text:
        return text
        
    try:
        # The specific pattern we found: 
        # The string stored in DB is characters that map to the original UTF-8 bytes via CP1256
        # So we encode to CP1256 to recover the bytes, then interpret those bytes as UTF-8
        fixed_bytes = text.encode('cp1256')
        fixed_text = fixed_bytes.decode('utf-8', errors='ignore')
        return fixed_text
    except Exception:
        # If transformation fails, return original text
        return text

def run_repair(dry_run=True):
    """
    Repair corrupted names in feeding_fingerprint_log.
    """
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        logger.info(f"Starting repair (Dry Run: {dry_run})")
        
        # 1. Select potentially corrupted records
        # Suspicious patterns: 
        # - Contains Micro Sign 'µ' (standard Mojibake artifact)
        # - Starts with 'ط' followed by other Arabic-looking soup like 'طµ'
        # Or just iterate all and try to fix valid arabic words that look wrong?
        # Safe approach: Iterate all records with non-empty person_name, try to decode.
        # If decode succeeds and result looks different, candidate for fix.
        
        cur.execute("""
            SELECT id, person_name 
            FROM feeding_fingerprint_log 
            WHERE person_name IS NOT NULL
        """)
        
        rows = cur.fetchall()
        logger.info(f"Scanning {len(rows)} records...")
        
        update_count = 0
        
        for row in rows:
            rec_id = row[0]
            original_name = row[1]
            
            # Heuristic: Check if name looks suspicious
            # Common artifact of this specific mojibake is 'µ' or 'ط'
            if 'µ' in original_name or 'ط' in original_name:
                fixed_name = fix_text(original_name)
                
                if fixed_name != original_name:
                    # Sanity check: Ensure the fixed name doesn't look like garbage too
                    # ideally it should be mainly Arabic chars
                    logger.info(f"ID {rec_id}: '{original_name}' -> '{fixed_name}'")
                    
                    if not dry_run:
                        cur.execute("""
                            UPDATE feeding_fingerprint_log
                            SET person_name = %s
                            WHERE id = %s
                        """, (fixed_name, rec_id))
                    
                    update_count += 1
        
        if not dry_run:
            conn.commit()
            logger.info("Changes committed to database.")
        else:
            conn.rollback()
            logger.info("Dry run complete - no changes made.")
            
        logger.info(f"Total records processed: {len(rows)}")
        logger.info(f"Total potential fixes: {update_count}")

    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error during repair: {e}")
        raise
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    is_dry_run = '--dry-run' in sys.argv
    run_repair(dry_run=is_dry_run)
