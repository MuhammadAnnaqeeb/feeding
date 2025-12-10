{
    'name': 'Feeding Management',
    'version': '1.0',
    'category': 'Human Resources',
    'summary': 'Integration with MSSQL Fingerprint and Hospital Data',
    'description': """
        Feeding Management System
        =========================
        
        This module provides integration with MSSQL database for:
        * Hospital management
        * Fingerprint attendance logs
        * Employee feeding tracking
        
        Features:
        ---------
        * View hospitals from MSSQL database
        * Track fingerprint attendance logs
        * Real-time data from external MSSQL server via PostgreSQL FDW
        * Readonly access to ensure data integrity
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': ['base', 'hr'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'views/hospital_views.xml',
        'views/fingerprint_log_views.xml',
        'views/user_views.xml',
        'views/fingerprint_summary_views.xml',
        'views/fingerprint_permission_views.xml',
        'views/fingerprint_report_wizard_views.xml',
        'reports/report_actions.xml',
        'reports/fingerprint_report_template.xml',
        'reports/hello_test_report.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
