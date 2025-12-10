# -*- coding: utf-8 -*-
"""
Hospital model - represents the actual hospital/facility.
Hospital sectors (departments) belong to hospitals.
"""
from odoo import models, fields, api


class Hospital(models.Model):
    _name = 'feeding.hospital'
    _description = 'Hospital'
    _order = 'name'
    
    name = fields.Char(string='Hospital Name', required=True)
    name_ar = fields.Char(string='Hospital Name (Arabic)')
    code = fields.Char(string='Code', help='Short code for the hospital')
    
    # Configuration
    is_test_database = fields.Boolean(
        string='Test Database',
        default=False,
        help='Check if this hospital data is from a test database'
    )
    
    # Legacy fields kept for backward compatibility
    hospital_name_en = fields.Char(
        string='Hospital Name (English)',
        compute='_compute_legacy_names',
        store=True
    )
    hospital_name_ar = fields.Char(
        string='Hospital Name (Arabic - Legacy)',
        compute='_compute_legacy_names',
        store=True
    )
    
    # Relations
    hospital_sector_ids = fields.One2many(
        'feeding.hospital.sector',
        'hospital_id',
        string='Hospital Sectors'
    )
    
    employee_ids = fields.Many2many(
        'feeding.employee',
        string='Employees',
        compute='_compute_employee_ids'
    )
    
    # Counts
    sector_count = fields.Integer(
        compute='_compute_sector_count',
        string='Sector Count'
    )
    
    employee_count = fields.Integer(
        compute='_compute_employee_count',
        string='Employee Count'
    )
    
    # Timestamps
    created_at = fields.Datetime(string='Created At', default=fields.Datetime.now)
    updated_at = fields.Datetime(string='Updated At')
    
    active = fields.Boolean(default=True)
    
    # Display name
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('name', 'name_ar')
    def _compute_legacy_names(self):
        """Compute legacy name fields for backward compatibility"""
        for record in self:
            record.hospital_name_en = record.name
            record.hospital_name_ar = record.name_ar
    
    @api.depends('name', 'name_ar')
    def _compute_display_name(self):
        """Compute display name preferring Arabic"""
        for record in self:
            if record.name_ar:
                record.display_name = record.name_ar
            else:
                record.display_name = record.name or f'Hospital {record.id}'
    
    def _compute_sector_count(self):
        """Count hospital sectors"""
        for record in self:
            record.sector_count = len(record.hospital_sector_ids)
    
    def _compute_employee_ids(self):
        """Get all employees across all sectors"""
        for record in self:
            record.employee_ids = record.hospital_sector_ids.mapped('employee_ids')
    
    def _compute_employee_count(self):
        """Count all employees across all sectors"""
        for record in self:
            record.employee_count = sum(
                sector.employee_count for sector in record.hospital_sector_ids
            )
    
    def action_view_sectors(self):
        """Open hospital sectors for this hospital"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Sectors - {self.display_name}',
            'res_model': 'feeding.hospital.sector',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {
                'default_hospital_id': self.id,
            },
        }
    
    def action_view_employees(self):
        """Open all employees in this hospital"""
        self.ensure_one()
        sector_ids = self.hospital_sector_ids.ids
        return {
            'type': 'ir.actions.act_window',
            'name': f'Employees - {self.display_name}',
            'res_model': 'feeding.employee',
            'view_mode': 'list,form',
            'domain': [('hospital_sector_id', 'in', sector_ids)],
        }
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs for all sectors in this hospital"""
        self.ensure_one()
        sector_ids = self.hospital_sector_ids.ids
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.display_name}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_id', 'in', sector_ids)],
            'context': {
                'search_default_this_week': 1,
            },
        }