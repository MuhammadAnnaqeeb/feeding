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
- No database tables on MSSQL created by Odoo, instead create it on PostgreSQL
- Direct access to MSSQL data through PostgreSQL FDW
- Some MSSQL Views can be created and customized to serve the pupose for Odoo

## Support

For issues or questions, contact your system administrator.

## Project Structure
- `odoo/` - Odoo 19 source code (do not modify)
- `custom-addons/` - Our custom Odoo modules
- Module in development: `feeding`
- `SQLQueriesForFeeding/` - SQL queries for feeding module
   Which contains 3 directories:
      -- `MSSQL` queries run on mssql database
      --  `PostgreSQL` queries run on postgresql database
      -- `ResultsINCSV` results of SQL queries for feeding module


## Tech Stack
- Odoo 19 Community Edition
- Python 3.x (system Python, no venv) ranges from python 3.10 to 3.14
- PostgreSQL database 18
- MSSQL database 2022
- PostgreSQL FDW extension

## Development Setup
- VS Code with Odoo extension
- Debugging via launch.json configuration
- Database: [feeding] on postgresql and [CentralFingerprintDB] on mssql

## Coding Conventions
- Follow Odoo development guidelines
- Maximum line length: 120 characters
- Module structure follows Odoo standards
- No Javascript coding
- The mssql database is readonly. Unless it is required to add new fields or modify the structure of the database, the mssql database should not be modified.
- Using Foreign Data wrapper for now. Unless it is required to use mssql driver or odbc to retrieve data from mssql, do not drop the FDW.
- Currently the interface of the app is in English. It should be changed to Arabic.
- All View And Table Create Scripts  and hospital codes and names are stored in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition`


## Current Focus
Working on
Working on feeding module for [describe what it does]

## Notes
- Odoo source is kept for IDE IntelliSense but excluded from Antigravity
- Use `--dev xml` flag for faster XML reloading during development
```