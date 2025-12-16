# -*- coding: utf-8 -*-
"""
Fingerprint Report Wizard - generates PDF reports using on-the-fly summary computation.
All SQL queries converted to ORM.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, AccessError


class FingerprintReportWizard(models.TransientModel):
    _name = 'feeding.fingerprint.report.wizard'
    _description = 'Fingerprint Report Generation Wizard'
    
    hospital_id = fields.Selection(
        selection='get_hospital_selection',
        string='Hospital',
        required=True,
        help='Select the hospital to generate report for'
    )
    
    hospital_name = fields.Char(
        string='Hospital Name',
        compute='_compute_hospital_name',
        readonly=True
    )
    
    employee_ids = fields.Many2many(
        'feeding.employee',
        string='Employees',
        domain="[('id', 'in', allowed_employee_ids)]",
        help='Select specific employees. List is filtered by employees who have attendance logs in this hospital.'
    )
    
    allowed_employee_ids = fields.Many2many(
        'feeding.employee',
        'feeding_report_wizard_allowed_employee_rel',
        'wizard_id',
        'employee_id',
        string='Allowed Employees',
        compute='_compute_allowed_employees',
        help='Technical field to filter employees based on hospital'
    )
    
    date_from = fields.Date(
        string='From Date',
        required=True,
        default=fields.Date.today,
        help='Start date for the report'
    )
    
    date_to = fields.Date(
        string='To Date',
        required=True,
        default=fields.Date.today,
        help='End date for the report'
    )
    
    @api.depends('hospital_id')
    def _compute_hospital_name(self):
        """Get hospital name from feeding.hospital.sector using ORM"""
        for record in self:
            if record.hospital_id:
                hospital_id_int = int(record.hospital_id)
                hospital_sector = self.env['feeding.hospital.sector'].browse(hospital_id_int)
                if hospital_sector.exists():
                    record.hospital_name = hospital_sector.hospital_name_ar or hospital_sector.hospital_name_en or 'Unknown'
                else:
                    record.hospital_name = 'Unknown'
            else:
                record.hospital_name = ''

    @api.depends('hospital_id')
    def _compute_allowed_employees(self):
        """Filter employees based on hospital logs using ORM"""
        for record in self:
            if record.hospital_id:
                hospital_id_int = int(record.hospital_id)
                
                # Find employees who have logs in this hospital using ORM
                logs = self.env['feeding.fingerprint.log'].search([
                    ('hospital_id', '=', hospital_id_int)
                ], limit=10000)
                
                badge_numbers = list(set(logs.mapped('badge_number')))
                
                if badge_numbers:
                    employees = self.env['feeding.employee'].search([
                        ('badge_number', 'in', badge_numbers)
                    ])
                    record.allowed_employee_ids = employees
                else:
                    record.allowed_employee_ids = False
            else:
                record.allowed_employee_ids = False
    
    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        """Validate date range"""
        for record in self:
            if record.date_from > record.date_to:
                raise ValidationError(_('Start date must be before or equal to end date'))
    
    def _check_user_permission(self):
        """Check if current user has permission to generate report for selected hospital"""
        self.ensure_one()
        
        # Admin and system users bypass permission checks
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            return True
        
        # Check if user has any permissions for this hospital
        permission_model = self.env['feeding.fingerprint.permission']
        allowed_hospitals = permission_model.get_allowed_hospitals(self.env.user.id)
        
        if int(self.hospital_id) not in allowed_hospitals:
            raise AccessError(_('You do not have permission to view fingerprint data for this hospital'))
        
        return True
    
    def _get_allowed_badge_numbers(self):
        """Get list of badge numbers the current user can view"""
        self.ensure_one()
        
        # Admin users can see all
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            return 'all'
        
        permission_model = self.env['feeding.fingerprint.permission']
        return permission_model.get_allowed_employees(self.env.user.id, int(self.hospital_id))
    
    def _get_report_data(self):
        """
        Generate fingerprint summary data ON THE FLY for the report.
        Uses generate_summary from fingerprint_summary model instead of querying stored data.
        """
        self.ensure_one()
        
        # Check permissions
        self._check_user_permission()
        allowed_badges = self._get_allowed_badge_numbers()
        
        # Determine badge numbers to include
        badge_numbers = None
        if allowed_badges != 'all':
            if self.employee_ids:
                # User specified specific employees
                requested_badges = self.employee_ids.mapped('badge_number')
                # Verify user has permission for requested badges
                for badge in requested_badges:
                    if badge not in allowed_badges:
                        raise AccessError(_(
                            'You do not have permission to view employee with badge number: %s'
                        ) % badge)
                badge_numbers = list(requested_badges)
            else:
                # Include all allowed employees
                badge_numbers = list(allowed_badges) if allowed_badges else None
        elif self.employee_ids:
            # User is admin but specified specific employees
            badge_numbers = list(self.employee_ids.mapped('badge_number'))
        
        # Generate summary ON THE FLY using the new method
        summary_model = self.env['feeding.fingerprint.summary']
        summary_data = summary_model.generate_summary(
            hospital_ids=[int(self.hospital_id)],
            badge_numbers=badge_numbers,
            date_from=self.date_from,
            date_to=self.date_to,
        )
        
        return summary_data
    
    def action_generate_report(self):
        """Generate PDF report"""
        self.ensure_one()
        
        # Get report data (generated on the fly)
        report_data = self._get_report_data()
        
        if not report_data:
            raise ValidationError(_('No fingerprint data found for the selected criteria'))
        
        # Return report action with data
        return self.env.ref('feeding.action_fingerprint_attendance_report').report_action(
            self, 
            data={
                'hospital_id': int(self.hospital_id),
                'hospital_name': self.hospital_name,
                'date_from': str(self.date_from),
                'date_to': str(self.date_to),
                'printed_by': self.env.user.name,
                'printed_on': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'summary_data': report_data,  # Pass summary data directly
            }
        )
    
    @api.model
    def get_hospital_selection(self):
        """Get list of hospitals the current user can access using ORM"""
        HospitalSector = self.env['feeding.hospital.sector']
        
        # Admin users can see all hospitals
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            hospitals = HospitalSector.search([], order='hospital_name_ar')
        else:
            # Get hospitals user has permissions for
            permission_model = self.env['feeding.fingerprint.permission']
            allowed_hospital_ids = permission_model.get_allowed_hospitals(self.env.user.id)
            
            if not allowed_hospital_ids:
                return []
            
            hospitals = HospitalSector.browse(allowed_hospital_ids)
        
        return [
            (str(h.id), h.hospital_name_ar or h.hospital_name_en or f'Hospital {h.id}')
            for h in hospitals
        ]
