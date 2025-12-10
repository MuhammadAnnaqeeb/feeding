# -*- coding: utf-8 -*-
"""
Hospital Sector model - represents a sector/department within a hospital.
This model replaces the former feeding.hospital which mapped to FDW.
Each hospital can have multiple sectors (doctors, nurses, employees, etc.)
"""
from odoo import models, fields, api


class HospitalSector(models.Model):
    _name = 'feeding.hospital.sector'
    _description = 'Hospital Sector (Department within Hospital)'
    _order = 'hospital_id, sector_id'
    
    # Formerly: hospital_name_en, hospital_name_ar from the FDW table
    name = fields.Char(string='Name', compute='_compute_name', store=True)
    
    # Relations to parent models
    hospital_id = fields.Many2one(
        'feeding.hospital',
        string='Hospital',
        required=True,
        ondelete='cascade',
        help='Parent hospital this sector belongs to'
    )
    
    sector_id = fields.Many2one(
        'feeding.sector',
        string='Sector Type',
        required=True,
        ondelete='restrict',
        help='Category of employees (doctors, nurses, etc.)'
    )
    
    # Legacy fields from former FDW table - kept for data migration
    hospital_name_en = fields.Char(string='Hospital Name (English)')
    hospital_name_ar = fields.Char(string='Hospital Name (Arabic)')
    database_name = fields.Char(string='Database Name', help='Original MSSQL database name')
    
    # Timestamps
    created_at = fields.Datetime(string='Created At', default=fields.Datetime.now)
    updated_at = fields.Datetime(string='Updated At')
    
    # Relations to employees
    employee_ids = fields.One2many(
        'feeding.employee',
        'hospital_sector_id',
        string='Employees'
    )
    
    employee_count = fields.Integer(
        compute='_compute_employee_count',
        string='Employee Count'
    )
    
    # Fingerprint logs relation (via hospital_id field in logs)
    # Note: This is computed based on matching the legacy hospital_id
    fingerprint_log_count = fields.Integer(
        compute='_compute_fingerprint_log_count',
        string='Fingerprint Log Count'
    )
    
    active = fields.Boolean(default=True)
    
    # Display name
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('hospital_id', 'sector_id', 'hospital_name_ar', 'hospital_name_en')
    def _compute_name(self):
        """Compute name from hospital and sector"""
        for record in self:
            hospital_name = record.hospital_name_ar or record.hospital_name_en or ''
            if record.hospital_id and record.sector_id:
                record.name = f"{record.hospital_id.name} - {record.sector_id.name}"
            elif hospital_name:
                record.name = hospital_name
            else:
                record.name = f"Hospital Sector {record.id}"
    
    @api.depends('hospital_name_ar', 'hospital_name_en', 'hospital_id', 'sector_id')
    def _compute_display_name(self):
        """Compute display name preferring Arabic"""
        for record in self:
            if record.hospital_name_ar:
                record.display_name = record.hospital_name_ar
            elif record.hospital_name_en:
                record.display_name = record.hospital_name_en
            elif record.hospital_id and record.sector_id:
                record.display_name = f"{record.hospital_id.display_name} - {record.sector_id.display_name}"
            else:
                record.display_name = f'Hospital Sector {record.id}'
    
    def _compute_employee_count(self):
        """Count employees in this hospital sector"""
        for record in self:
            record.employee_count = len(record.employee_ids)
    
    def _compute_fingerprint_log_count(self):
        """Count fingerprint logs for this hospital sector"""
        for record in self:
            # Legacy behavior: use the record ID as hospital_id in fingerprint logs
            record.fingerprint_log_count = self.env['feeding.fingerprint.log'].search_count([
                ('hospital_id', '=', record.id)
            ])
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs filtered by this hospital sector"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.display_name}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {
                'default_hospital_id': self.id,
                'search_default_this_week': 1,
            },
        }
    
    def action_view_employees(self):
        """Open employees in this hospital sector"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Employees - {self.display_name}',
            'res_model': 'feeding.employee',
            'view_mode': 'list,form',
            'domain': [('hospital_sector_id', '=', self.id)],
            'context': {
                'default_hospital_sector_id': self.id,
            },
        }
