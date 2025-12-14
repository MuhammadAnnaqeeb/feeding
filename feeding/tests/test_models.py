# -*- coding: utf-8 -*-
"""
Base test class for feeding module tests.
Provides common setup and helper methods.
"""
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'feeding')
class FeedingTestCase(TransactionCase):
    """Base test case for feeding module."""
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        
        # Create base sector for tests
        cls.test_sector = cls.env['feeding.sector'].create({
            'name': 'Test Sector',
            'name_ar': 'قطاع اختبار',
        })
        
        # Create base hospital for tests
        cls.test_hospital = cls.env['feeding.hospital'].create({
            'name': 'Test Hospital',
            'name_ar': 'مستشفى اختبار',
        })
        
        # Create hospital sector
        cls.test_hospital_sector = cls.env['feeding.hospital.sector'].create({
            'hospital_id': cls.test_hospital.id,
            'sector_id': cls.test_sector.id,
            'hospital_name_ar': 'مستشفى اختبار - قطاع',
        })
        
    def create_test_employee(self, **kwargs):
        """Helper to create a test employee."""
        vals = {
            'badge_number': f'TEST{self.env["feeding.employee"].search_count([])+1:03d}',
            'person_name': 'Test Employee',
            'national_id': '12345678901234',
            'employee_type': 'daily',
            'hospital_sector_ids': [self.test_hospital_sector.id],
        }
        vals.update(kwargs)
        return self.env['feeding.employee'].create(vals)


    # no one should be allowed to create fingerprint log except for testing
    
    def create_test_fingerprint_log(self, employee=None, **kwargs):
        #Helper to create a test fingerprint log.
        from datetime import datetime
        vals = {
            'badge_number': employee.badge_number if employee else 'TEST001',
            'person_name': employee.person_name if employee else 'Test Employee',
            'check_time': datetime.now(),
            'check_type': 'I',
            'hospital_id': self.test_hospital_sector.id if self.test_hospital_sector else 1,
        }
        if employee:
            vals['employee_id'] = employee.id
            vals['hospital_sector_id'] = employee.hospital_sector_id.id
        vals.update(kwargs)
        return self.env['feeding.fingerprint.log'].create(vals)
    
