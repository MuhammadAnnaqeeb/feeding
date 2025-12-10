## Modification Plan
I want to resume the development of the feeding module with the plan suggested by the AI agent previously, but with some modifications that applies to even the previous steps that were made:

### First Step: switch from FDW to ETL:
I want to switch from FDW to ETL, because FDw has certain limitaions for example:
https://github.com/tds-fdw/tds_fdw/issues/349
Feature Request: LIMIT and COUNT pushdown #349

So when when limit is not pushed down through fdw, when a user queries postgresql for example:
SELECT * FROM dbo.fingerprint_logs LIMIT 1;

The query will be executed on the postgresql side, but the limit will not be applied on the mssql side, so the query will return all the rows from the mssql side, and then the limit will be applied on the postgresql side, which is not efficient.
Imagine 10 million rows passed from mssql to postgresql, for only 1 row needed, this is not efficient.

Also FDW prevents all one2many and many2many and many2one relations from being created. This degrades programming flexibility.

I want to switch away from FDW to ETL, to avoid this issue; however i need the tables to be renamed to the default naming scheme so in `custom_addons/feeding/models/fingerprint_log.py` i want to remove these lines:
    _auto = False  # Don't create table - use existing foreign table
    _table = 'fingerprint_logs_with_national_id'  # Map to PostgreSQL foreign table
so i can still coonect to FDW not for direct access from application. but possibly as one of many ways of ETL.

### Second Step:
Avoid All SQL Queries in python code. switch to ORM.

### Third Step:
Put back all the one2many and many2one and many2many relations that was prohibited because of FDW.
First rename the hospital model to Sector of hospital. It should be editable for super admin. Add new models for hospital and sector.
Sector means a group of employees, either doctors, or nurses or other employees.

Also add  a field whether this database is a test database or not. 

Also make the user model editable , with permission only for fingerprint admins. 
it should has an optional odoo user id. also many2one relation to sector and many2many relation to hospital.
Also the user model should be renamed to employee and have a type which is a selection between daily employye and primary employee and doctor.

### Fourth step:
now resume implementing the original plan proposed for fixing the permissions.
I need an xml security rules file in the security folder, fulfilling that the fingerprint viewer can only see the users he is assigned to see. Also when adding a permission to a fingerprint viewer user, modify the original permission instead of making a new permission. load the original permission of the fingerprint viewer user and modify it instead of creating a new permission.


 
### Fifth step:
with the above modifications, resume the original plan proposed for Feeding module. This was proposed based on the `custom_addons/feeding/Readme.md` file.

However The qulaifying is slightly changed:
 -Instead of 11 hours attndance: the rules is split:
    - emmployees which are allowed to come before 8:30 am and leave after 2:00 pm (6 hours attendance) or 5:00 pm ( 9 hours attendance) or 8:00 pm( 12 hours attendance).
    - emmployees which are allowed to come before 8:30 pm and leave after 8:00 am. (night shift, 12 hours attendance)
    - daily employees have 5 excuses for 15 minutes late  per month. any other excuse is like absent and should not deserve a meal.
    -primary employees which are allowed 15 minutes more than normal without excuses in late coming and early going every day,not limited. 

    - primary employees are allowed to come late or leave ealry  1 or 2 or 3 hours total per day. i.e,  attending from 8:45 to 9 is considered 1 hour late, attending from 9 to 10 is considered 2 hours late and  attending from 10 to 11 is considered 3 hours late. leaving 11 to 12 is considered 3 hours early, leaving from 12 to 1 is considered 2 hours early and leaving from 1 to 1:45 is conidered 1 hour early.  however these hours are counted as part of their absence days. every 6 hours deduct 1 day of absence.

    - Absence days should be calculated based on the above rules.and viewed per user. viewing permission should be granted only to fingerprint admins, fingerprint viewers and feeding admins.

### Fifth step:
now fix the printing in the generate report. 
    

### Sixth step:
Last but not least. Propose solid plan for ETL (Extract Transform Load) to transfer data from mssql to postgresql.

A plan for every way of the following with pros and cons and scripts:

- using FDW to read mssql and write in postgresql
- using pgloader to read mssql and write in postgresql 
- using python script to read mssql and write in postgresql:
    - Python SQL Driver - mssql-python (preview)
    - Python SQL Driver - pyodbc
    - Python SQL Driver - pymssql

note that workplace and job are not in the current dtabase. instead their csv  are available in `./SQLQueriesForFeed/EmployeesData/data_of_daily_employees_cleaned.csv` and `./SQLQueriesForFeed/EmployeesData/data_of_primary_employees.csv`

