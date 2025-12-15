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
- `odoo/` - Odoo 18 Community Edtion source code (do not modify ), the code is grabbed with git from https://github.com/odoo/odoo/tree/18.0 with depth of 1 most commonly to save bandwidth.
- `custom-addons/` - Our custom Odoo modules
- Module in development: `feeding`
- `SQLQueriesForFeeding/` - SQL queries for feeding module
   Which contains 3 directories:
      -- `MSSQL` queries run on mssql database
      --  `PostgreSQL` queries run on postgresql database
      -- `ResultsINCSV` results of SQL queries for feeding module


## Tech Stack
- Odoo 19 8Community Edition
- Python 3.x (system Python, no venv) ranges from python 3.10.12 to 3.14
- PostgreSQL database 18.1
- MSSQL database 2022 or later
- PostgreSQL TDS_FDW extension (Deprecated,To be removed)
- pgloader (To be added)

## Development Setup
- Antigravity (https://antigravity.io/) with Odoo extension
- Debugging via launch.json configuration
- Database: [feeding] on postgresql and [CentralFingerprintDB] on mssql

## Datbase Setup
- currently the postgreSQL has Foreign Table which are stored in Microsoft SQL Server
- The MSSQL user has readonly permission ont the database and also has view definition permission and the permission is setup on mssql using `SQLQueriesForFeeding\MSSQL\GiveReadPermissionTofdw_readonly.sql` and `SQLQueriesForFeeding\MSSQL\GrantViewDefinitionOfCentralFingerprintDBTofdw_readonly.sql` 
and verified through `SQLQueriesForFeeding\MSSQL\Verifyfdw_readonlyWasGivenReadPermission.sql`
- The Odoo pulls data from Odoo Object Relational Mapping (ORM) which generates a SQL Query that queries the PostgreSQL Foreign Tables which pulls the data fom MSSQL.
- every time a table columns are change or a anew table or view is introduced in mssql, FDW needs to be rebuilded using `SQLQueriesForFeeding\PostgreSQL\full_reboot_fdw_sequence_with_remote_server_and_view.sql`
-The current mechanism is pullig through FDW.
- Many indexes were created on the foreign tables in PostgreSQL to speed up the queries. As the data is not updated often, the indexes are not updated often. The size of data exceed 10 Millions rows.


### Alternative Database Setup which should be evaluated:


#### Techinque of Pushing Data from MSSQL to PostgreSQL
-Other technique could be pushing through FDW. The MSSQL could run a daily Job most probably at 10 am Egypt local time to push daily data of fingerprint logs and new users. 
- This could only be done if it does not corrupt the data in Odoo.
- A Downtime could be planned around 30 minutes if required if it is risky to allow acces to postgresl from odoo and mssql in same time. This time should be known and fairly predictable with some allowance.
- It should be configurable that the task could be done by night at 10 pm Egypt local time as an alternative.
- After this task is done, the report calulation fo the feeding should run and finish before 11 am.
-If no downtime is required and only some performance hit while users use Odoo please let me know, and to what degree is the performance hit. All users of Odoo are around 50 users and the setup is a 16GB Odoo server with PostgreSQL on it and MSSQL on another server with around 10GB/s connection between them. all employees are around 12000 and they do from 0 to  say 50 fingerprint daily. with the most common pattern of 2 to 50. fingerprints is pushed only once a day. id there is a downtime it should be pushed then.

### Technique of pulling data from MSSQL to PostgreSQL  via an Odoo cron job
-Evaluete if this technique has more flexibility in development and testing.
-Evalute the performance compare to other techiques.
-Data would be pulled daily at 10 am Egypt local time.
-Report calculation should be done before 11 am Egypt local time.
-Dropping FDW would not disable the application as a copy is stored in PostgreSQL.
-pulling data can be customized to use SQL queries if the structure of MSSQL and PostgreSQL do not match.
-Odoo would be responsible on managing foreign key and one2many and many2one and many2many relationships. correct me if i am wrong or if this is posible on the current technique of having foreign tables in PostgreSQL pulled from MSSQL through ORM.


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

## Hospital names
 please use the full arabic name given below when available, some other hosital have a variation of the name adding d for doctors   or adding nurse or a misspelling of it for nurses .note that hospital names are in file `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\hospitals.csv` which is the data of table defined in `SQLQueriesForFeeding\MSSQLTablesAndViewsDefinition\hospitals.sql`. Hospital names are used in the odoo module to select the hospital via a drop down menu. Might be used to define a Selection Field in Odoo. And provide a SQL Query to translate the hospital name to the full arabic name.
 (arabic name would be on the next line):

d
أطباء
nurse
 تمريض
 doctor
 أطباء

Cardio     
أكاديمية جراحة القلب والصدر 
Clinic
عيادات خارجية
Elder 
مستشفى الشهيد أحمد شوقي لطب المسنين
Emergancy
  مستشفى الطوارئ
Genatic
 مستشفى الوراثة
IT 
مبنى التدريب والتطوير
Internal 
مستشفى الباطنة
Manag2 
ملحق الإدارة المركزية
Management 
الإدارة المركزية
Mnazer 
 المناظير
Pharmacy 
مبنى الصيدلة
Sico 
مركز  أ.د. أحمد عكاشة للطب النفسي
Surg 
مستشفى الجراحة


## Current Focus
Current Development is on localhost. Odoo and postgresql and mssql are running on localhost.

Working on feeding module for fingerprint summary viewing and reporting and generating PDF Reports and Feeding requesting and analyzing who deserves the feeding and who is not and generating a report of this.

The Entire GUI should be translated to arabic. Currently it is in English.

Odoo users are called in the UI as users.  while users are called in  the UI employees. Fee l free to change this in the code. All need to be arbic in UI so that the UI is consistent.


The entire Documentation is in Arabic in `custom_addons\documentation_snapshots` in images. This include the mockups of the interface and the report.

#### First the fingerprint project
There should be a screen ( i.e, Odoo list view) that an Odoo admin can use to assign a user to view the fingerprint summary and print the fingerprint summary report.

##### Permissions Screen 
The screen could be a multistage process to avoid using javascript or would better be a custom dashboard which can show all lists (screen) side by side. In the first Frame the admin views a list of all registered odoo users (portal users), who have an account on the server. It is a multiselect list, where the admin can select multiple users. In the Second frame the admin selects a hospital from a drop down menu. In the third frame, a multiselect list appears where the admin can select multiple employees to give the user permissions on viewing their fingerprint and printing PDF reports. Only PDF reports should be allowed. No Excel reports is allowed at all in all the app. currently some Excel reports are genereated bu this should be disable.

This Screen should be the main screen presented to a group called fingerprint admins. Only The super admin ( the odoo admin ) can add users to fingerprint admin through Odoo account management. 

The toolbar should have buttons as:
- Add Permission to manage selected employees
- Add Permission to manage all employees in th hospital (current or furure)
- Remove permission to manage selected employees
- Remove permission to manage all employees in th hospital (current or furure)

the users with these added permission should be added to a group called fingerprint viewers. 


##### Fingerprint report generating screen
This Screen should be the main screen for users of fingerprint viewers.
In this screen, the user should select a hospital from a drop down menu. Only hospitals that he has permission on employees in them should appear. After that, employees shoul appear in a list view  in side bar filtered by the hospital selected. The user should be allowed to slect a from time and to time and generate the PDF report. The report should be downloadable or vieweable whether in same window view reload or in new window or in lower half of the window.

The Format of the report should be:
Printed by: The One who printed this report
Printed on: Date and Time
Hospital Name: The Hospital selected
From: The From date selected
To: The To date selected
=================================
No. | Badge Number | Name | Date |Fingerprint log Times

Note that badge number is translated in Arabic to
 الرقم الكودي 
 
 Fingerprint log times is aggregated from the fingerprint logs in the database. The aggregation is from midnight to midnight. The aggregation is done though `fingerprint_summary` model.

##### Previous work
 It was needed that when i open the list view of hospitals to have a button to generate another list view this list view contains all fingerprint logs filtered with hospitals chosen and this list view opens  a new winow in same position by reloading the page.  This was done and then broken by changing hospital_code to hospital_id. It would be better if the list view was generated in the same window in a side bar and the page was not reloaded through a custom dashboard without javascript.


#### Second the feeding project
I need to add model for feeding orders.  portal users can order food for them or other users using the portal . or a user only 1 food order  can be ordered for him in a 12 hours period. period start from 8 am to 8 pm or 8pm to 8 am cairo time. i need users to be linked to user info in the user_info in the fdw to mssql as it have the badge number. also i need day shift employees to be able to order for food for night shift users. 

Daily report should be genereated in PDF and kept in the server, with Date and time of generation and who generated it. 

The daily report should be generated at 10 am.

The default food type oof employees should be: Cooked Food for  day shift from 8 am to 8 pm and Dry Food for night shift from 8 pm to 8 am. Some users can have different food type. Only the cooking admin could change the food type for an employee. The average price of Dry Food is 140 EGP and the average price of Cooked Food is 160 EGP For the duration from 02/05/2025 to 01/05/2026.



The Desrvence report: 
from the fingerprint logs, calulate the real attendance time.
For 12 hours or 24 hours attendance, meals are deserved, without calculating any late attendance or attendance permissions as in the commitee decison.

No food is deserved if the employee has less than 12 hours attendance, with some exceptions of these 2 classes:
- Nursing and Radiology technichians who operate the Radiology equipments.
- Nursing and radiology technician and Physicists who operate the MRI equipments and the CT equipmentds and Radioactive diagnostic Devices.
As these classes deserve a dry food in their shifts.

Note that only those who have their names in  the main duty roster deserve food. Any one who is not in the duty roster should not deserve food. Those in the Additional duty roster do not deserver food.

Those having a 24 hours shift deserve food for both day and night.
Those who do not deserve food and ordered food should be discovered in the next day report. Two possible punishments which only the cooking admin could apply:
- Cancel the next deserved order
- Deduct the price from the next salary.

Another Exception that also deserve 200 ml of milk although their shift is less than 12 hours is these 6 classes:
- العاملين بالمغسلة
-العاملين بالتعقيم
-  العاملين بالمحرقة 
-العاملين بالكسح
-العاملين بالتشهيلات
-السباكين

Another Exception that deserve the food order although less than 12 hours shift is the following 5 classes:
- Disabled employee: 1 hour in Attendance  or departure
- Employees with a disabled son or daughter: 1 hour in Attendance  or departure
- Employee who is breastfeeding her baby till he reach 2 years: 1 hour in Attendance  or departure
- Employee  who is pregnant since the sixth month: 1 hour in Attendance  or departure
- Sunday 2 hours in attendance for prayers for Chrisitan employees
- Day and night permissions from an hour to 3 hours, which should be accumulated and deducted from day leave credits.


Every day a report is sent to the feeding department with the feeding orders at 10 am according to those ordered and are in the roster. Each hospital should have a separate report sent to the feeding department. Note that in the database a hospital could have multiple database where one represent the doctors aother represent the nurses and the last represent the employees.  These 3 should appear as lines in the combined report.

A form to order food for every shift for every operating department should be added. Also a collective daily report and monthly report and from selected date to another selected date should be added.

Departments inside the hospital should be added.

Before 11 am the daily report should be generated  about deservenced in the previous day and sent to the feeding department.
A collective report should appear for the total  number of meals deserved and non-deserved and the type of the  meals and the total price and the total number of employees deserved and non-deserved.

There is Chrisian Fasing Meals. Only the cooking admin could change the meal type of the employee to Christian fasting meal.
Christian fasting meal is translated as 
 وجببة صيامي

There should be an audit for who registered the meals. A list of who registered the meal for a non-desrving employees and a list for non-deserving employees should be generated in a daily report at 10 am.

Some employees could order the meal for themselves while others have an assigned employee to order for them. 

All reports should have the name of the person who generated it and when was it generated. All reports should be generated in PDF.



##### Main Feeding Screens:

###### Order Permission Screen

The screen could be a multistage process to avoid using javascript or would better be a custom dashboard which can show all lists (screen) side by side. In the first Frame the admin views a list of all registered odoo users (portal users), who have an account on the server. It is a multiselect list, where the admin can select multiple users. In the Second frame the admin selects a hospital from a drop down menu. In the third frame, a multiselect list appears where the admin can select multiple employees to give the user permissions to order the food for  other employees.

This Screen should be the main screen presented to a group called ordering admins. Only The super admin ( the odoo admin ) can add users to ordering admin through Odoo account management. 

The toolbar should have buttons as:
- Add Permission to manage selected employees
- Add Permission to manage all employees in th hospital (current or furure)
- Remove permission to manage selected employees
- Remove permission to manage all employees in th hospital (current or furure)

the users with these added permission should be added to a group called ordering users 

###### Order Screen
The order screen should be a multiselect list of employees, where the user can select multiple employees. Two buttons are available to order. The first to oder Day meal (8 am- 8 pm) and the second to order Night meal (8 pm- 8 am). 


###### Daily Report Screen of deseved meals
This shows those who attended 11 hours or more and deserve a meal. Every name should be followed by the type of the meal. This appears the next day at 10 am.
How to calculate the attendance interval:
- for daily shift find the earliest and latest fingerprint log from 6 am to  10 pm
- for night shift find the earliest and latest fingerprint log from 8 pm to 10 am
-calculate the difference in time for them

###### Daily Report Screen of undeserved meals
This shows those who attended less than 11 hours and deserve a meal. Every name should be followed by the type of the meal. This appears the next day at 10 am.


##### Daily report of ordered meals
This shows those who ordered meals. Every name should be followed by the type of the meal. This appears the same day at 10 am.


###### Confirming the deserving meals
This screen is a list where for every non-deserving employee there is a dropfown menu which the cooking admin can select one of the 5 classes:
- Disabled employee: 1 hour in Attendance  or departure
- Employees with a disabled son or daughter: 1 hour in Attendance  or departure
- Employee who is breastfeeding her baby till he reach 2 years: 1 hour in Attendance  or departure
- Employee  who is pregnant since the sixth month: 1 hour in Attendance  or departure
- Sunday 2 hours in attendance for prayers for Chrisitan employees
- Day and night permissions from an hour to 3 hours, which should be accumulated and deducted from day leave credits.

The cooking admin can then confirm the deserving meals, or press another button to say he does not deserve. 

After finishing reviviwing all cases the cooking admin can press a button to confirm all the deserving meals.

###### Roster permission Screen

The screen could be a multistage process to avoid using javascript or would better be a custom dashboard which can show all lists (screen) side by side. In the first Frame the admin views a list of all registered odoo users (portal users), who have an account on the server. It is a multiselect list, where the admin can select multiple users. In the Second frame the admin selects a hospital from a drop down menu. In the third frame, a multiselect list appears where the admin can select multiple employees to give the user permissions to add an employee to the roster.

This Screen should be the main screen presented to a group called roster admins. Only The super admin ( the odoo admin ) can add users to roster admin through Odoo account management. 

The toolbar should have buttons as:
- Add Permission to manage selected employees
- Add Permission to manage all employees in th hospital (current or furure)
- Remove permission to manage selected employees
- Remove permission to manage all employees in th hospital (current or furure)

the users with these added permission should be added to a group called roster admins. The cooking admin can view rosters without editing.  

###### The roster screen
This screen shows the roster of the employees. It should be a multiselect list where the admin can select multiple employees whom he is allowed to add to the roster. This is the main screen of a group called roster entry users. 

## Notes
- Odoo source is kept for IDE IntelliSense but excluded from Antigravity
- Use `--dev xml` flag for faster XML reloading during development
```