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