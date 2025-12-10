# -*- coding: utf-8 -*-
"""
Employee model - replaces former feeding.user model.
Employees belong to hospital sectors and have various types.
"""
from odoo import models, fields, api


class Employee(models.Model):
    _name = 'feeding.employee'
    _description = 'Employee'
    _order = 'person_name'
    
    # Core identification fields
    badge_number = fields.Char(string='Badge Number', required=True, index=True)
    person_name = fields.Char(string='Person Name', required=True)
    national_id = fields.Char(string='National ID', index=True)
    
    # Employee type
    employee_type = fields.Selection([
        ('daily', 'Daily Employee'),
        ('primary', 'Primary Employee'),
        ('doctor', 'Doctor'),
    ], string='Employee Type', required=True, default='daily')
    
    # Link to Odoo user (optional)
    odoo_user_id = fields.Many2one(
        'res.users',
        string='Odoo User',
        ondelete='set null',
        help='Link to Odoo user account if this employee has portal access'
    )
    
    # Relations to hospital structure
    hospital_sector_id = fields.Many2one(
        'feeding.hospital.sector',
        string='Hospital Sector',
        ondelete='set null',
        help='Primary hospital sector this employee belongs to'
    )
    
    sector_id = fields.Many2one(
        'feeding.sector',
        string='Sector Type',
        related='hospital_sector_id.sector_id',
        store=True,
        readonly=True,
        help='Employee category (doctors, nurses, etc.)'
    )
    
    hospital_ids = fields.Many2many(
        'feeding.hospital',
        'feeding_employee_hospital_rel',
        'employee_id',
        'hospital_id',
        string='Hospitals',
        help='All hospitals this employee works at'
    )
    
    # Fingerprint logs relation
    fingerprint_log_ids = fields.One2many(
        'feeding.fingerprint.log',
        'employee_id',
        string='Fingerprint Logs'
    )
    
    fingerprint_log_count = fields.Integer(
        compute='_compute_fingerprint_log_count',
        string='Fingerprint Count'
    )
    
    # Attendance tracking (for Step 5)
    monthly_excuses_used = fields.Integer(
        string='Monthly Excuses Used',
        default=0,
        help='Number of 15-minute late excuses used this month (max 5 for daily employees)'
    )
    
    # Timestamps
    created_at = fields.Datetime(string='Created At', default=fields.Datetime.now)
    updated_at = fields.Datetime(string='Updated At')
    
    active = fields.Boolean(default=True)
    
    # Display name
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('person_name', 'badge_number')
    def _compute_display_name(self):
        """Compute display name for record identification"""
        for record in self:
            if record.person_name and record.badge_number:
                record.display_name = f"{record.person_name} ({record.badge_number})"
            elif record.person_name:
                record.display_name = record.person_name
            elif record.badge_number:
                record.display_name = record.badge_number
            else:
                record.display_name = f"Employee {record.id}"
    
    def _compute_fingerprint_log_count(self):
        """Count fingerprint logs for this employee"""
        FingerprintLog = self.env['feeding.fingerprint.log']
        for record in self:
            # Count by badge_number for compatibility with existing data
            record.fingerprint_log_count = FingerprintLog.search_count([
                ('badge_number', '=', record.badge_number)
            ])
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs for this employee"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.person_name}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('badge_number', '=', self.badge_number)],
            'context': {
                'default_badge_number': self.badge_number,
                'search_default_this_week': 1,
            },
        }
    
    def action_view_filtered_logs_multi(self):
        """Open fingerprint logs for multiple selected employees"""
        badge_numbers = self.mapped('badge_number')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fingerprint Logs - Selected Employees',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('badge_number', 'in', badge_numbers)],
            'context': {
                'search_default_group_user': 1,
            },
        }
    
    _sql_constraints = [
        ('badge_number_uniq', 'unique(badge_number, hospital_sector_id)',
         'Badge number must be unique within a hospital sector!'),
    ]
