from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = 'res.users'
    
    def get_fingerprint_employee_ids(self):
        """
        Return list of employee IDs that this user can view.
        Includes:
        1. Employees explicitly assigned via permission records
        2. All employees in hospitals where user has 'can_view_all_employees' permission
        """
        self.ensure_one()
        
        # If user is fingerprint admin, return all employee IDs
        if self.has_group('feeding.group_fingerprint_admin'):
            return self.env['feeding.employee'].search([]).ids
        
        # Initialize empty list
        employee_ids = []
        
        # Get all permission records for this user
        Permission = self.env['feeding.fingerprint.permission']
        permissions = Permission.search([('user_id', '=', self.id)])
        
        # 1. Add explicitly assigned employees
        for perm in permissions:
            if perm.employee_ids:
                employee_ids.extend(perm.employee_ids.ids)
        
        # 2. Add all employees from hospitals with full access
        hospitals_full_access = permissions.filtered(
            lambda p: p.hospital_id and p.all_employees
        ).mapped('hospital_id')
        
        if hospitals_full_access:
            hospital_employees = self.env['feeding.employee'].search([
                ('hospital_ids', 'in', hospitals_full_access)
            ])
            employee_ids.extend(hospital_employees.ids)
        
        # Remove duplicates and return
        return list(set(employee_ids))
    
    def get_fingerprint_hospital_ids(self):
        """
        Return list of hospital IDs that this user can view.
        Includes all hospitals from permission records.
        """
        self.ensure_one()
        
        # If user is fingerprint admin, return all hospital IDs
        if self.has_group('feeding.group_fingerprint_admin'):
            return self.env['feeding.hospital'].search([]).ids
        
        # Get hospitals from permission records
        Permission = self.env['feeding.fingerprint.permission']
        permissions = Permission.search([
            ('user_id', '=', self.id),
            ('hospital_id', '!=', False)
        ])
        
        return permissions.mapped('hospital_id')
    
    def get_fingerprint_hospitals_full_access(self):
        """
        Return list of hospital IDs where user has 'all_employees' permission.
        """
        self.ensure_one()
        
        # If user is fingerprint admin, return all hospital IDs
        if self.has_group('feeding.group_fingerprint_admin'):
            return self.env['feeding.hospital'].search([]).ids
        
        # Get hospitals with full access permission
        Permission = self.env['feeding.fingerprint.permission']
        permissions = Permission.search([
            ('user_id', '=', self.id),
            ('hospital_id', '!=', False),
            ('all_employees', '=', True)
        ])
        
        return permissions.mapped('hospital_id')

    def get_fingerprint_badge_numbers(self):
        """
        Return list of badge numbers that this user can view.
        Used by ir.rules to filter fingerprint logs and employees by badge_number
        instead of employee_id (which may be NULL from ETL data).
        """
        self.ensure_one()
        
        # If user is fingerprint admin, return all badge numbers
        if self.has_group('feeding.group_fingerprint_admin'):
            return self.env['feeding.employee'].search([]).mapped('badge_number')
        
        badge_numbers = []
        
        Permission = self.env['feeding.fingerprint.permission']
        permissions = Permission.search([('user_id', '=', self.id)])
        
        for perm in permissions:
            if perm.employee_ids:
                badge_numbers.extend(perm.employee_ids.mapped('badge_number'))
        
        return list(set(badge_numbers))