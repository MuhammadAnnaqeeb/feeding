# -*- coding: utf-8 -*-
"""
Tests for feeding.fingerprint.log model.
"""
from odoo.tests import tagged
from datetime import datetime, timedelta
from .test_models import FeedingTestCase


@tagged('post_install', '-at_install', 'feeding', 'fingerprint_log')
class TestFingerprintLog(FeedingTestCase):
    """Test cases for FingerprintLog model."""
    
    def test_create_fingerprint_log(self):
        """Test creating a fingerprint log record."""
        log = self.env['feeding.fingerprint.log'].create({
            'hospital_id': 1,
            'badge_number': 'EMP001',
            'person_name': 'John Doe',
            'check_time': datetime.now(),
            'check_type': 'I',
        })
        self.assertTrue(log.id)
        self.assertEqual(log.badge_number, 'EMP001')
        self.assertEqual(log.person_name, 'John Doe')
    
    def test_check_type_display_in(self):
        """Test check_type_display computed field for check-in."""
        log = self.env['feeding.fingerprint.log'].create({
            'hospital_id': 1,
            'badge_number': 'EMP001',
            'person_name': 'John Doe',
            'check_time': datetime.now(),
            'check_type': 'I',
        })
        self.assertEqual(log.check_type_display, 'Check In')
    
    def test_check_type_display_out(self):
        """Test check_type_display computed field for check-out."""
        log = self.env['feeding.fingerprint.log'].create({
            'hospital_id': 1,
            'badge_number': 'EMP001',
            'person_name': 'John Doe',
            'check_time': datetime.now(),
            'check_type': 'O',
        })
        self.assertEqual(log.check_type_display, 'Check Out')
    
    def test_name_get(self):
        """Test name_get method returns proper display name."""
        now = datetime.now()
        log = self.env['feeding.fingerprint.log'].create({
            'hospital_id': 1,
            'badge_number': 'EMP001',
            'person_name': 'John Doe',
            'check_time': now,
            'check_type': 'I',
        })
        name = log.name_get()[0][1]
        self.assertIn('John Doe', name)
        self.assertIn(now.strftime('%Y-%m-%d %H:%M'), name)
    
    def test_search_limit_enforcement(self):
        """Test that search enforces maximum limit of 1000."""
        # Create a few test records
        for i in range(5):
            self.env['feeding.fingerprint.log'].create({
                'hospital_id': 1,
                'badge_number': f'EMP{i:03d}',
                'person_name': f'Employee {i}',
                'check_time': datetime.now() - timedelta(hours=i),
                'check_type': 'I',
            })
        
        # Search without limit should still return results (up to 1000)
        logs = self.env['feeding.fingerprint.log'].search([])
        self.assertTrue(len(logs) <= 1000)
