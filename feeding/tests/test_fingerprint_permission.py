# -*- coding: utf-8 -*-
"""
Tests for feeding.fingerprint.permission model.
"""
from odoo.tests import tagged
from odoo.exceptions import ValidationError
from .test_models import FeedingTestCase


@tagged('post_install', '-at_install', 'feeding', 'permission')
class TestFingerprintPermission(FeedingTestCase):
    """Test cases for FingerprintPermission model."""
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Create test users
        cls.admin_user = cls.env['res.users'].create({
            'name': 'Fingerprint Admin',
            'login': 'fp_admin',
            'email': 'fp_admin@example.com',
        })
        cls.viewer_user = cls.env['res.users'].create({
            'name': 'Fingerprint Viewer',
            'login': 'fp_viewer',
            'email': 'fp_viewer@example.com',
        })
    
    def test_create_permission_all_employees(self):
        """Test creating a permission for all employees."""
        permission = self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': True,
        })
        self.assertTrue(permission.id)
        self.assertTrue(permission.all_employees)
        self.assertTrue(permission.active)
    
    def test_create_permission_specific_employees(self):
        """Test creating a permission for specific employees."""
        # Create a test employee first
        try:
            Employee = self.env['feeding.employee']
        except KeyError:
            Employee = self.env['feeding.user']
        
        employee = Employee.create({
            'badge_number': 'PERM001',
            'person_name': 'Permission Test Employee',
        })
        
        permission = self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': False,
            'employee_ids': [(6, 0, [employee.id])],
        })
        self.assertTrue(permission.id)
        self.assertFalse(permission.all_employees)
        self.assertEqual(len(permission.employee_ids), 1)
    
    def test_permission_constraint_no_employees(self):
        """Test that permission requires employees or all_employees flag."""
        with self.assertRaises(ValidationError):
            self.env['feeding.fingerprint.permission'].create({
                'user_id': self.viewer_user.id,
                'hospital_id': 1,
                'all_employees': False,
                # No employee_ids specified - should raise ValidationError
            })
    
    def test_permission_constraint_both_specified(self):
        """Test that permission can't have both all_employees and specific employees."""
        try:
            Employee = self.env['feeding.employee']
        except KeyError:
            Employee = self.env['feeding.user']
        
        employee = Employee.create({
            'badge_number': 'PERM002',
            'person_name': 'Test Employee',
        })
        
        with self.assertRaises(ValidationError):
            self.env['feeding.fingerprint.permission'].create({
                'user_id': self.viewer_user.id,
                'hospital_id': 1,
                'all_employees': True,
                'employee_ids': [(6, 0, [employee.id])],  # Both specified - error
            })
    
    def test_can_user_view_employee_all(self):
        """Test can_user_view_employee with all_employees permission."""
        self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': True,
        })
        
        result = self.env['feeding.fingerprint.permission'].can_user_view_employee(
            self.viewer_user.id, 'ANY_BADGE', 1
        )
        self.assertTrue(result)
    
    def test_get_allowed_hospitals(self):
        """Test getting allowed hospitals for a user."""
        self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': True,
        })
        self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 2,
            'all_employees': True,
        })
        
        hospitals = self.env['feeding.fingerprint.permission'].get_allowed_hospitals(
            self.viewer_user.id
        )
        self.assertIn(1, hospitals)
        self.assertIn(2, hospitals)
    
    def test_display_name_all_employees(self):
        """Test display name for all employees permission."""
        permission = self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': True,
        })
        self.assertIn('All Employees', permission.display_name)
        self.assertIn('Fingerprint Viewer', permission.display_name)
    
    def test_permission_deactivation(self):
        """Test that deactivating a permission stops access."""
        permission = self.env['feeding.fingerprint.permission'].create({
            'user_id': self.viewer_user.id,
            'hospital_id': 1,
            'all_employees': True,
        })
        
        # Initially should have access
        result = self.env['feeding.fingerprint.permission'].can_user_view_employee(
            self.viewer_user.id, 'ANY_BADGE', 1
        )
        self.assertTrue(result)
        
        # Deactivate permission
        permission.active = False
        
        # Should no longer have access
        result = self.env['feeding.fingerprint.permission'].can_user_view_employee(
            self.viewer_user.id, 'ANY_BADGE', 1
        )
        self.assertFalse(result)
