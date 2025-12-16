# -*- coding: utf-8 -*-
"""
Roster Permission model - controls who can add employees to the roster.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RosterPermission(models.Model):
    _name = 'feeding.roster.permission'
    _description = 'Roster Entry Permission'
    _order = 'user_id, hospital_name'
    _rec_name = 'display_name'
    
    user_id = fields.Many2one(
        'res.users',
        string='Odoo User',
        required=True,
        ondelete='cascade',
        help='The user who can add employees to the roster'
    )
    
    hospital_id = fields.Integer(
        string='Hospital ID',
        required=True,
        index=True
    )
    
    hospital_id_selection = fields.Selection(
        selection='_get_hospital_selection',
        string='Hospital',
        help='Select hospital for this permission'
    )
    
    hospital_name = fields.Char(
        string='Hospital Name',
        compute='_compute_hospital_name',
        store=True
    )
    
    employee_ids = fields.Many2many(
        'feeding.employee',
        'feeding_roster_permission_employee_rel',
        'permission_id',
        'employee_id',
        string='Employees',
        help='Specific employees this user can add to roster'
    )
    
    all_employees = fields.Boolean(
        string='All Employees',
        default=False,
        help='If checked, user can add any employee in the hospital to roster'
    )
    
    granted_by_id = fields.Many2one(
        'res.users',
        string='Granted By',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    granted_date = fields.Datetime(
        string='Granted Date',
        default=fields.Datetime.now,
        readonly=True
    )
    
    display_name = fields.Char(
        compute='_compute_display_name',
        store=True
    )
    
    active = fields.Boolean(default=True)
    
    _sql_constraints = [
        ('user_hospital_unique', 'unique(user_id, hospital_id)',
         'A roster permission for this user and hospital already exists!')
    ]
    
    @api.depends('user_id', 'hospital_name', 'all_employees')
    def _compute_display_name(self):
        for record in self:
            user_name = record.user_id.name or 'Unknown'
            hospital = record.hospital_name or 'Unknown Hospital'
            perm_type = 'All Employees' if record.all_employees else f'{len(record.employee_ids)} employees'
            record.display_name = f"{user_name} - {hospital} ({perm_type})"
    
    @api.depends('hospital_id')
    def _compute_hospital_name(self):
        for record in self:
            if record.hospital_id:
                hospital = self.env['feeding.hospital.sector'].browse(record.hospital_id)
                if hospital.exists():
                    record.hospital_name = hospital.hospital_name_ar or hospital.hospital_name_en or 'Unknown'
                else:
                    record.hospital_name = 'Unknown'
            else:
                record.hospital_name = ''
    
    @api.model
    def _get_hospital_selection(self):
        """Get list of hospitals for selection dropdown."""
        hospitals = self.env['feeding.hospital.sector'].search([], order='hospital_name_ar')
        return [(str(h.id), h.hospital_name_ar or h.hospital_name_en or f'Hospital {h.id}') for h in hospitals]
    
    @api.onchange('hospital_id_selection')
    def _onchange_hospital_id_selection(self):
        if self.hospital_id_selection:
            self.hospital_id = int(self.hospital_id_selection)
    
    @api.constrains('all_employees', 'employee_ids')
    def _check_employees(self):
        """Ensure either all_employees or specific employees are set."""
        for record in self:
            if not record.all_employees and not record.employee_ids:
                raise ValidationError(_(
                    'You must either select specific employees or check "All Employees"'
                ))
    
    @api.model
    def can_user_add_to_roster(self, user_id, employee_id, hospital_id):
        """Check if user can add an employee to the roster."""
        permissions = self.search([
            ('user_id', '=', user_id),
            ('hospital_id', '=', hospital_id),
            ('active', '=', True)
        ])
        
        if not permissions:
            return False
        
        for perm in permissions:
            if perm.all_employees:
                return True
            if employee_id in perm.employee_ids.ids:
                return True
        
        return False
