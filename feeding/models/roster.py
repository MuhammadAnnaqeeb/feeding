# -*- coding: utf-8 -*-
"""
Roster model - tracks which employees are on the main duty roster.
Only employees on the main roster deserve meals.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class Roster(models.Model):
    _name = 'feeding.roster'
    _description = 'Duty Roster'
    _order = 'date desc, employee_id'
    _rec_name = 'display_name'
    
    employee_id = fields.Many2one(
        'feeding.employee',
        string='Employee',
        required=True,
        ondelete='cascade'
    )
    
    hospital_sector_id = fields.Many2one(
        'feeding.hospital.sector',
        string='Hospital Sector',
        related='employee_id.hospital_sector_id',
        store=True
    )
    
    date = fields.Date(
        string='Date',
        required=True,
        default=fields.Date.today,
        index=True
    )
    
    shift_type = fields.Selection([
        ('day', 'Day Shift (8 AM - 8 PM)'),
        ('night', 'Night Shift (8 PM - 8 AM)'),
        ('24h', '24 Hour Shift')
    ], string='Shift', required=True, default='day')
    
    roster_type = fields.Selection([
        ('main', 'Main Duty Roster'),
        ('additional', 'Additional Roster')
    ], string='Roster Type', required=True, default='main',
       help='Only employees on Main Duty Roster deserve meals')
    
    added_by_id = fields.Many2one(
        'res.users',
        string='Added By',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    added_date = fields.Datetime(
        string='Added Date',
        default=fields.Datetime.now,
        readonly=True
    )
    
    display_name = fields.Char(
        compute='_compute_display_name',
        store=True
    )
    
    notes = fields.Text(string='Notes')
    
    active = fields.Boolean(default=True)
    
    _sql_constraints = [
        ('employee_date_shift_unique',
         'unique(employee_id, date, shift_type)',
         'Employee already has a roster entry for this date and shift!')
    ]
    
    @api.depends('employee_id', 'date', 'shift_type')
    def _compute_display_name(self):
        for record in self:
            shift = dict(self._fields['shift_type'].selection).get(record.shift_type, '')
            record.display_name = f"{record.employee_id.person_name or 'Unknown'} - {record.date} ({shift})"
    
    @api.model
    def is_on_main_roster(self, employee_id, date, shift_type=None):
        """Check if employee is on main roster for given date/shift."""
        domain = [
            ('employee_id', '=', employee_id),
            ('date', '=', date),
            ('roster_type', '=', 'main'),
            ('active', '=', True)
        ]
        
        if shift_type:
            domain.append(('shift_type', 'in', [shift_type, '24h']))
        
        return self.search_count(domain) > 0
    
    @api.model
    def get_roster_employees(self, date, hospital_sector_id=None, shift_type='day', roster_type='main'):
        """Get all employees on roster for given date/shift."""
        domain = [
            ('date', '=', date),
            ('roster_type', '=', roster_type),
            ('active', '=', True)
        ]
        
        if hospital_sector_id:
            domain.append(('hospital_sector_id', '=', hospital_sector_id))
        
        if shift_type:
            domain.append(('shift_type', 'in', [shift_type, '24h']))
        
        entries = self.search(domain)
        return entries.mapped('employee_id')
