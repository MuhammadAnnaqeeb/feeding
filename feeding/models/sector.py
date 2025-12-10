# -*- coding: utf-8 -*-
"""
Sector model for employee category groupings (doctors, nurses, employees, etc.)
"""
from odoo import models, fields, api


class Sector(models.Model):
    _name = 'feeding.sector'
    _description = 'Sector (Employee Category)'
    _order = 'name'
    
    name = fields.Char(string='Sector Name', required=True)
    name_ar = fields.Char(string='Sector Name (Arabic)')
    code = fields.Char(string='Code', help='Short code for the sector')
    description = fields.Text(string='Description')
    
    # Relations
    hospital_sector_ids = fields.One2many(
        'feeding.hospital.sector',
        'sector_id',
        string='Hospital Sectors'
    )
    
    active = fields.Boolean(default=True)
    
    # Display name
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('name', 'name_ar')
    def _compute_display_name(self):
        """Compute display name preferring Arabic"""
        for record in self:
            if record.name_ar:
                record.display_name = record.name_ar
            else:
                record.display_name = record.name or f'Sector {record.id}'
