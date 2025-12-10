# -*- coding: utf-8 -*-
"""
Tests for feeding.hospital model.
Note: After Step 3, this will test feeding.hospital.sector
"""
from odoo.tests import tagged
from .test_models import FeedingTestCase


@tagged('post_install', '-at_install', 'feeding', 'hospital')
class TestHospital(FeedingTestCase):
    """Test cases for Hospital model."""
    
    def test_create_hospital(self):
        """Test creating a hospital record."""
        hospital = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Central Hospital',
            'hospital_name_ar': 'المستشفى المركزي',
            'database_name': 'central_db',
        })
        self.assertTrue(hospital.id)
        self.assertEqual(hospital.hospital_name_en, 'Central Hospital')
        self.assertEqual(hospital.hospital_name_ar, 'المستشفى المركزي')
    
    def test_display_name_arabic(self):
        """Test display_name prefers Arabic name."""
        hospital = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Central Hospital',
            'hospital_name_ar': 'المستشفى المركزي',
        })
        self.assertEqual(hospital.display_name, 'المستشفى المركزي')
    
    def test_display_name_english_fallback(self):
        """Test display_name falls back to English when no Arabic."""
        hospital = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Central Hospital',
        })
        self.assertEqual(hospital.display_name, 'Central Hospital')
    
    def test_display_name_id_fallback(self):
        """Test display_name falls back to ID when no names."""
        hospital = self.env['feeding.hospital'].create({
            'database_name': 'test_db',
        })
        self.assertIn('Hospital', hospital.display_name)
    
    def test_name_get(self):
        """Test name_get method returns proper display name."""
        hospital = self.env['feeding.hospital'].create({
            'hospital_name_ar': 'المستشفى المركزي',
        })
        name = hospital.name_get()[0][1]
        self.assertEqual(name, 'المستشفى المركزي')
    
    def test_action_view_fingerprint_logs(self):
        """Test action to view fingerprint logs for hospital."""
        hospital = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Test Hospital',
        })
        action = hospital.action_view_fingerprint_logs()
        self.assertEqual(action['type'], 'ir.actions.act_window')
        self.assertEqual(action['res_model'], 'feeding.fingerprint.log')
        self.assertIn(('hospital_id', '=', hospital.id), action['domain'])
    
    def test_action_view_filtered_logs_multi(self):
        """Test action to view logs for multiple hospitals."""
        hospital1 = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Hospital 1',
        })
        hospital2 = self.env['feeding.hospital'].create({
            'hospital_name_en': 'Hospital 2',
        })
        hospitals = hospital1 | hospital2
        action = hospitals.action_view_filtered_logs_multi()
        self.assertEqual(action['type'], 'ir.actions.act_window')
        self.assertIn('in', str(action['domain']))
