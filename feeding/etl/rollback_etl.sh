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