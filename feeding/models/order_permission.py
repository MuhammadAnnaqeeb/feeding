# -*- coding: utf-8 -*-
"""
Order Permission model - controls who can order food for which employees.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class OrderPermission(models.Model):
    _name = 'feeding.order.permission'
    _description = 'Food Order Permission'
    _order = 'user_id, hospital_name'
    _rec_name = 'display_name'
    
    user_id = fields.Many2one(
        'res.users',
        string='Odoo User',
        required=True,
        ondelete='cascade',
        help='The user who can place food orders'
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
        'feeding_order_permission_employee_rel',
        'permission_id',
        'employee_id',
        string='Employees',
        help='Specific employees this user can order for'
    )
    
    all_employees = fields.Boolean(
        string='All Employees',
        default=False,
        help='If checked, user can order for all employees in the hospital'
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
         'A permission for this user and hospital already exists!')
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
    def get_allowed_employees(self, user_id, hospital_id):
        """Get list of employee IDs the user can order for."""
        permissions = self.search([
            ('user_id', '=', user_id),
            ('hospital_id', '=', hospital_id),
            ('active', '=', True)
        ])
        
        if not permissions:
            return []
        
        # Check if any permission grants all employees
        for perm in permissions:
            if perm.all_employees:
                return 'all'
        
        # Collect specific employee IDs
        employee_ids = []
        for perm in permissions:
            employee_ids.extend(perm.employee_ids.ids)
        
        return list(set(employee_ids))
    
    @api.model
    def can_user_order_for(self, user_id, employee_id, hospital_id):
        """Check if user can order for a specific employee."""
        allowed = self.get_allowed_employees(user_id, hospital_id)
        if allowed == 'all':
            return True
        return employee_id in allowed
