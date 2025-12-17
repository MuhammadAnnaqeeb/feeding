from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class FingerprintPermission(models.Model):
    _name = 'feeding.fingerprint.permission'
    _description = 'Fingerprint Viewing Permission'
    _rec_name = 'display_name'
    
    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        ondelete='cascade',
        help='Odoo user who is granted permission to view fingerprint data'
    )
    
    hospital_id_selection = fields.Selection(
        selection='_get_hospital_selection',
        string='Hospital',
        help='Select the hospital'
    )
    
    hospital_id = fields.Integer(
        string='Hospital ID',
        required=True,
        help='Hospital context for this permission'
    )
    
    hospital_name = fields.Char(
        string='Hospital Name',
        compute='_compute_hospital_name',
        store=True,
        help='Hospital name for display'
    )
    
    employee_ids = fields.Many2many(
        'feeding.employee',
        string='Employees',
        help='Select specific employees for this permission'
    )
    
    available_employee_ids = fields.Many2many(
        'feeding.employee',
        compute='_compute_available_employees',
        string='Available Employees',
        help='Employees with fingerprint logs in the selected hospital'
    )
    
    all_employees = fields.Boolean(
        string='All Employees',
        default=False,
        help='If checked, permission applies to all current and future employees in the hospital'
    )
    
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Uncheck to revoke permission without deleting the record'
    )
    
    granted_by_id = fields.Many2one(
        'res.users',
        string='Granted By',
        default=lambda self: self.env.user,
        readonly=True,
        help='User who granted this permission'
    )
    
    granted_date = fields.Datetime(
        string='Granted Date',
        default=fields.Datetime.now,
        readonly=True,
        help='When permission was granted'
    )
    
    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=False
    )
    
    @api.model
    def _get_hospital_selection(self):
        """Get list of hospitals for selection dropdown using ORM"""
        hospitals = self.env['feeding.hospital.sector'].search([], order='hospital_name_ar')
        return [
            (str(h.id), h.hospital_name_ar or h.hospital_name_en or f'Hospital {h.id}')
            for h in hospitals
        ]
    
    @api.depends('hospital_id')
    def _compute_available_employees(self):
        """Compute employees who have fingerprint logs in the selected hospital"""
        FingerprintLog = self.env['feeding.fingerprint.log']
        Employee = self.env['feeding.employee']
        
        for record in self:
            if record.hospital_id:
                # Get distinct badge_numbers from fingerprint logs using ORM
                log_groups = FingerprintLog.read_group(
                    domain=[('hospital_id', '=', record.hospital_id)],
                    fields=['badge_number'],
                    groupby=['badge_number']
                )
                badge_numbers = [g['badge_number'] for g in log_groups if g['badge_number']]
                
                # Find employees with these badge numbers
                employees = Employee.search([('badge_number', 'in', badge_numbers)])
                record.available_employee_ids = employees
            else:
                record.available_employee_ids = Employee.browse()
    
    @api.onchange('hospital_id_selection')
    def _onchange_hospital_id_selection(self):
        """Update hospital_id when selection changes"""
        if self.hospital_id_selection:
            self.hospital_id = int(self.hospital_id_selection)
    
    @api.depends('hospital_id')
    def _compute_hospital_name(self):
        """Get hospital name from feeding.hospital model using ORM"""
        Hospital = self.env['feeding.hospital']
        for record in self:
            if record.hospital_id:
                hospital = Hospital.browse(record.hospital_id)
                if hospital.exists():
                    record.hospital_name = hospital.hospital_name_ar or hospital.hospital_name_en or 'Unknown'
                else:
                    record.hospital_name = 'Unknown'
            else:
                record.hospital_name = ''
    
    @api.depends('user_id', 'hospital_name', 'employee_ids', 'all_employees')
    def _compute_display_name(self):
        """Compute display name for the record"""
        for record in self:
            user_name = record.user_id.name if record.user_id else 'No User'
            hospital = record.hospital_name or 'No Hospital'
            
            if record.all_employees:
                employee_part = 'All Employees'
            elif record.employee_ids:
                count = len(record.employee_ids)
                if count == 1:
                    employee_part = record.employee_ids[0].person_name or record.employee_ids[0].badge_number
                else:
                    employee_part = f'{count} Employees'
            else:
                employee_part = 'No Employees'
            
            record.display_name = f"{user_name} - {hospital} - {employee_part}"
    
    @api.constrains('employee_ids', 'all_employees')
    def _check_employee_specification(self):
        """Ensure either specific employees or all employees is selected"""
        for record in self:
            if not record.all_employees and not record.employee_ids:
                raise ValidationError(_('Please select employees or check "All Employees"'))
            if record.all_employees and record.employee_ids:
                raise ValidationError(_('Cannot specify both "All Employees" and specific employees'))
    
    @api.model
    def can_user_view_employee(self, user_id, badge_number, hospital_id):
        """
        Check if a user has permission to view an employee's fingerprint data
        """
        # Check for all employees permission
        all_employees_perm = self.search([
            ('user_id', '=', user_id),
            ('hospital_id', '=', hospital_id),
            ('all_employees', '=', True),
            ('active', '=', True)
        ], limit=1)
        
        if all_employees_perm:
            return True
        
        # Check for specific employee permission via Many2many
        # We need to find if there's any permission record for this user/hospital
        # that includes the employee with this badge_number
        employee = self.env['feeding.employee'].search([('badge_number', '=', badge_number)], limit=1)
        if not employee:
            return False
            
        specific_perm = self.search([
            ('user_id', '=', user_id),
            ('hospital_id', '=', hospital_id),
            ('employee_ids', 'in', employee.id),
            ('active', '=', True)
        ], limit=1)
        
        return bool(specific_perm)
    
    
    @api.model
    def get_allowed_hospitals(self, user_id):
        """
        Get list of hospital IDs a user has any permissions for
        
        Args:
            user_id: ID of the Odoo user
            
        Returns:
            List of hospital IDs
        """
        permissions = self.search([
            ('user_id', '=', user_id),
            ('active', '=', True)
        ])
        
        return list(set(permissions.mapped('hospital_id')))

    @api.model
    def get_user_hospitals_with_full_access(self, user_id):
        """
        Get hospital IDs where user has 'all_employees' permission
        """
        permissions = self.search([
            ('user_id', '=', user_id),
            ('all_employees', '=', True),
            ('active', '=', True)
        ])
        return list(set(permissions.mapped('hospital_id')))
    
    @api.model
    def get_all_employee_ids_for_user(self, user_id):
        """
        Get all employee IDs a user can view across all hospitals
        
        Returns:
            List of employee IDs
        """
        employee_ids = []
        
        # Get all permissions for the user
        permissions = self.search([
            ('user_id', '=', user_id),
            ('active', '=', True)
        ])
        
        for perm in permissions:
            if perm.all_employees:
                # Get all employees in the hospital
                hospital_employees = self.env['feeding.employee'].search([
                    ('hospital_id', '=', perm.hospital_id)
                ])
                employee_ids.extend(hospital_employees.ids)
            elif perm.employee_ids:
                employee_ids.extend(perm.employee_ids.ids)
        
        return list(set(employee_ids))
    
    @api.model
    def get_allowed_employees(self, user_id, hospital_id=False):
        """
        Enhanced version that handles hospital filtering
        
        Args:
            user_id: User ID
            hospital_id: Hospital ID or False for all hospitals
            
        Returns:
            'all' if user has all employees permission, 
            else list of badge numbers
        """
        domain = [
            ('user_id', '=', user_id),
            ('active', '=', True)
        ]
        
        if hospital_id:
            domain.append(('hospital_id', '=', hospital_id))
        
        permissions = self.search(domain)
        
        # Check if any permission has all_employees
        if any(p.all_employees for p in permissions):
            return 'all'
        
        # Collect all allowed badge numbers
        badge_numbers = []
        for perm in permissions:
            badge_numbers.extend(perm.employee_ids.mapped('badge_number'))
        
        return list(set(badge_numbers))
