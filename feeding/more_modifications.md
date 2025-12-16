I modified the rules in `\custom_addons\feeding\models\attendance_calculator.py` to fix primary employee excuses calulation rules.
For 12h shifts, i fixed the eligibility for meals rules. 

I need to implemnt all feeding screens described in `\custom_addons\feeding\README.md`
also i need to fix the generate of fingerprint pdf report
and feeding eligibilty pdf report

i modified the etl strategy file and created scripts of etl at `\custom_addons\feeding\etl\etl_sync.py` yet although i made badge_number unique in mssql and in postgresql, yet i get this error when running etl_sync:

./etl_sync.py 
INFO:__main__:Starting ETL sync at 2025-12-15 16:24:00.857713
INFO:__main__:fingerprint_logs: 12613743 rows -> feeding_fingerprint_log: 0 rows
INFO:__main__:Synced 12613743 rows to feeding_fingerprint_log
INFO:__main__:hospitals: 55 rows -> feeding_hospital_sector: 0 rows
INFO:__main__:Synced 55 rows to feeding_hospital_sector
INFO:__main__:user_info: 17695 rows -> feeding_employee: 18013 rows
ERROR:__main__:ETL sync failed - rolled back: ON CONFLICT DO UPDATE command cannot affect row a second time
HINT:  Ensure that no rows proposed for insertion within the same command have duplicate constrained values.

Traceback (most recent call last):
  File "/home/m/feeding-dev/custom_addons/feeding/etl/./etl_sync.py", line 94, in <module>
    run_sync()
  File "/home/m/feeding-dev/custom_addons/feeding/etl/./etl_sync.py", line 80, in run_sync
    sync_table(conn, fdw_table, odoo_table, pk, columns)
  File "/home/m/feeding-dev/custom_addons/feeding/etl/./etl_sync.py", line 66, in sync_table
    cur.execute(upsert_sql)
psycopg2.errors.CardinalityViolation: ON CONFLICT DO UPDATE command cannot affect row a second time
HINT:  Ensure that no rows proposed for insertion within the same command have duplicate constrained values.

