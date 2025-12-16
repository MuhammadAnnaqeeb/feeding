{
    'name': 'Feeding Management',
    'version': '2.0',
    'category': 'Human Resources',
    'summary': 'Hospital Employee Fingerprint and Feeding Management',
    'description': """
        Feeding Management System
        =========================
        
        This module provides:
        * Hospital and sector management
        * Employee management with types (daily, primary, doctor)
        * Fingerprint attendance logs
        * Employee feeding tracking
        
        Features:
        ---------
        * Manage hospitals, sectors, and hospital sectors
        * Track fingerprint attendance logs
        * ETL-based data sync from MSSQL (replacing FDW)
        * Permission-based access control
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': ['base', 'hr'],
    'data': [
        # Security first
        'security/groups.xml',
        'security/feeding_groups.xml',
        'security/ir.model.access.csv',
        'security/fingerprint_security.xml',
        # Views - base models
        'views/sector_views.xml',
        'views/hospital_views.xml',
        'views/hospital_sector_views.xml',
        'views/employee_views.xml',
        # Views - fingerprint models
        'views/fingerprint_log_views.xml',
        'views/fingerprint_summary_views.xml',
        'views/fingerprint_permission_views.xml',
        'views/fingerprint_report_wizard_views.xml',
        'views/attendance_calculator_views.xml',
        # Views - feeding models
        'views/food_order_views.xml',
        'views/order_permission_views.xml',
        'views/roster_views.xml',
        'views/roster_permission_views.xml',
        # Legacy views (to be removed after migration)
        'views/user_views.xml',
        # Reports
        'reports/report_actions.xml',
        'reports/fingerprint_report_template.xml',
        'reports/hello_test_report.xml',
        # Menu (must be last)
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
