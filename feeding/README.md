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
- `odoo/` - Odoo 19 Community Edtion source code (do not modify ), the code is grabbed with git from https://github.com/odoo/odoo/tree/19.0 with depth of 1 most commonly to save bandwidth.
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
- PostgreSQL database 18.1
- MSSQL database 2022
- PostgreSQL TDS_FDW extension

## Development Setup
- VS Code with Odoo extension
- Debugging via launch.json configuration
- Database: [feeding] on postgresql and [CentralFingerprintDB] on mssql

## Datbase Setup
- currently the postgreSQL has Foreign Table which are stored in Microsoft SQL Server
- The MSSQL user has readonly permission ont the database and also has view definition permission and the permission is setup on mssql using `SQLQueriesForFeeding\MSSQL\GiveReadPermissionTofdw_readonly.sql` and `SQLQueriesForFeeding\MSSQL\GrantViewDefinitionOfCentralFingerprintDBTofdw_readonly.sql` 
and verified through `SQLQueriesForFeeding\MSSQL\Verifyfdw_readonlyWasGivenReadPermission.sql`
- The Odoo pulls data from Odoo Object Relational Mapping (ORM) which generates a SQL Query that queries the PostgreSQL Foreign Tables which pulls the data fom MSSQL.
- every time a table columns are change or a anew table or view is introduced in mssql, FDW needs to be rebuilded using `SQLQueriesForFeeding\PostgreSQL\full_reboot_fdw_sequence_with_remote_server_and_view.sql`



### Alternative Database Setup which should be evaluated:
-The current mechanism is pullig through FDW.

#### Techinque of Pushing Data from MSSQL to PostgreSQL
-Other technique could be pushing through FDW. The MSSQL could run a daily Job most probably at 10 am Egypt local time to push daily data of fingerprint logs and new users. 
- This could only be done if it does not corrupt the data in Odoo.
- A Downtime could be planned around 30 minutes if required if it is risky to allow acces to postgresl from odoo and mssql in same time. This time should be known and fairly predictable with some allowance.
- It should be configurable that the task could be done by night at 10 pm Egypt local time as an alternative.
- After this task is done, the report calulation fo the feeding should run and finish before 11 am.
-If no downtime is required and only some performance hit while users use Odoo please let me know, and to what degree is the performance hit. All users of Odoo are around 50 users and the setup is a 16GB Odoo server with PostgreSQL on it and MSSQL on another server with around 10GB/s connection between them. all employees are around 12000 and they do from 0 to  say 50 fingerprint daily. with the most common pattern of 2 to 50. fingerprints is pushed only once a day. id there is a downtime it should be pushed then.

#### Techinque of connecting Directly from Odoo to MSSQL and then saving fromm to PostgreSQL
- And this has to be done through a Python Package, one of the 3 options discuused at: https://learn.microsoft.com/en-us/sql/connect/python/python-driver-for-sql-server?view=sql-server-ver16 
which are:

- Python SQL Driver - mssql-python (preview)
- Python SQL Driver - pyodbc
- Python SQL Driver - pymssql


 


## MSSQL Database curent tables and Structure
- fingerprint_logs is able that has evevery fingerprint represented as a row. its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\fingerprint_logs.sql`
- hospitals is able that has every hospital represented as a row. its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\hospitals.sql` 
- daily_employees_info is able that has every employee represented as a row. its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\daily_employees_info.sql` 
- primary_employees_info is table that has every employee represented as a row. its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\primary_employees_info.sql` 
- user_info is able that has most users represented as a row. It only included users whose badge_number have the same name registered in every users.  Its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\user_info.sql`. The data in it is collected from fingerprint_logs and linked against data from daily_employees_info and primary_employees_info. The link is done through a join in the query which is `SQLQueriesForFeeding\MSSQL\add national_id_of_daily_employees_to_user_info.sql` and `SQLQueriesForFeeding\MSSQL\add national_id_of_primary_employees_to_user_info.sql` .  
- v_fingerprint_summary is a view that has a daily summary of fingerprints per her user per hospital per day from 12 am to 12 pm. its definition is in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\v_fingerprint_summary.sql`
-Note the Odoo module `custom_addons\feeding` uses some old table and view column called hoospital_code. this was removed later. This code was like 'H001' for hosiptal_id = 1. It start with H and is padded with zeroes.

### Alternative Database Structure
- instead of user_info large table use seperate tables per hospital. This will keep users with wrong data without disrupting of requiring some users to change their badge number and reuiring other users to get their national ids and change their names on all DBs to avoid mismatch. This could facilitate or not affect that when selecting a hospital only show users in this hospital with the exact name they registered in this hospital regradles of other names linked to this badge number in other hospitals. The behavoiur of  currently recommended by Dr. Ahmed Samir, the current reviewer of functionality. 

- Another structure is to have one big user info table but to allow repeated badge numbers and names and hospital ids. each combination of badge number and hospital id should have a unique name.

- Another structure is to split both user_info and fingerprint_logs per hospitals. This mirrors the original structure  still used but in hospitals. as every hospital has alreadyits database with these 2 tables and many other tables. CentalFingerprintDB merges the data  from most hospital leaving out a few that will be merged soon inShaaAllah. 


## Coding Conventions
- Follow Odoo development guidelines
- Maximum line length: 120 characters
- Module structure follows Odoo standards
- No Javascript coding
- The mssql database is readonly. Unless it is required to add new fields or modify the structure of the database, the mssql database should not be modified.
- Using Foreign Data wrapper for now. Unless it is required to use mssql driver or odbc to retrieve data from mssql, do not drop the FDW.
- Currently the interface of the app is in English. It should be changed to Arabic.
- All View And Table Create Scripts  and hospital codes and names are stored in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition`
- Odoo Module should not depend on any Enterpise Edition feature. nor depend on features deprecated in Odoo 19.



## Current Focus

Working on feeding module for fingerprint summary viewing and reporting and generating PDF Reports and Feeding requesting and analyzing who deserves the feeding and who is not and generating a report of this.

The Entire GUI should be translated to arabic. Currently it is in English.


The entire Documentation is in Arabic in `custom_addons\documentation_snapshots` in images. This include the mockups of the interface and the report.


## Notes
- Odoo source is kept for IDE IntelliSense but excluded from Antigravity
- Use `--dev xml` flag for faster XML reloading during development
```