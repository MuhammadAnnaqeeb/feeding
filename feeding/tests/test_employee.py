# -*- coding: utf-8 -*-
"""
Tests for feeding.employee model.
"""
from odoo.tests import tagged
from .test_models import FeedingTestCase


@tagged('post_install', '-at_install', 'feeding', 'employee')
class TestEmployee(FeedingTestCase):
    """Test cases for Employee model."""
    
    def test_create_employee(self):
        """Test creating an employee record."""
        employee = self.create_test_employee(
            badge_number='EMP001',
            person_name='Test Employee',
        )
        self.assertTrue(employee.id)
        self.assertEqual(employee.badge_number, 'EMP001')
        self.assertEqual(employee.person_name, 'Test Employee')
        self.assertEqual(employee.employee_type, 'daily')  # default
    
    def test_employee_types(self):
        """Test different employee types can be created."""
        for emp_type in ['daily', 'primary', 'internship_doctor']:
            employee = self.create_test_employee(
                badge_number=f'EMP_{emp_type}',
                person_name=f'{emp_type.title()} Employee',
                employee_type=emp_type,
            )
            self.assertEqual(employee.employee_type, emp_type)
    
    def test_display_name(self):
        """Test display name computation."""
        employee = self.create_test_employee(
            badge_number='EMP002',
            person_name='John Doe',
        )
        self.assertEqual(employee.display_name, 'John Doe (EMP002)')
    
    def test_hospital_sector_relation(self):
        """Test employee belongs to hospital sector."""
        employee = self.create_test_employee()
        self.assertEqual(employee.hospital_sector_id, self.test_hospital_sector)
        self.assertEqual(employee.sector_id, self.test_sector)
    
    def test_fingerprint_log_relation(self):
        """Test fingerprint logs relation."""
        employee = self.create_test_employee(badge_number='EMP003')
        
        # Create a fingerprint log for this employee
        self.create_test_fingerprint_log(employee=employee)
        
        # Check the computed count
        self.assertEqual(employee.fingerprint_log_count, 1)
    
    def test_action_view_fingerprint_logs(self):
        """Test action to view fingerprint logs."""
        employee = self.create_test_employee()
        action = employee.action_view_fingerprint_logs()
        self.assertEqual(action['type'], 'ir.actions.act_window')
        self.assertEqual(action['res_model'], 'feeding.fingerprint.log')
        self.assertIn(('badge_number', '=', employee.badge_number), action['domain'])
