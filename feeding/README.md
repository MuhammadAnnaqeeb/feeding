# Feeding Management Module

Odoo 19 module for integrating MSSQL fingerprint and hospital data via PostgreSQL FDW.

## Prerequisites

1. PostgreSQL 14 with tds_fdw extension installed
2. Foreign tables configured: `hospitals` and `fingerprint_logs`
3. User mapping configured for your Odoo database user

## Installation

1. Copy this `feeding` folder to your Odoo addons directory
2. Restart Odoo server:
   ```bash
   sudo systemctl restart odoo
   # OR
   ./odoo-bin -d m -u feeding
   ```
3. Go to Apps → Update Apps List
4. Search for "Feeding Management"
5. Click Install

## Features

- View hospitals from MSSQL database
- Track fingerprint attendance logs
- Real-time data sync via PostgreSQL FDW
- Readonly access ensures data integrity

## Usage

After installation:
1. Go to Feeding menu
2. View Hospitals - displays all hospitals from MSSQL
3. View Fingerprint Logs - displays attendance records

## Technical Details

- Models use `_auto = False` to map to existing foreign tables
- All fields are readonly
- No database tables created by Odoo
- Direct access to MSSQL data through PostgreSQL FDW

## Support

For issues or questions, contact your system administrator.
