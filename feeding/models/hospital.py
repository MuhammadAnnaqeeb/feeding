from odoo import models, fields, api


class Hospital(models.Model):
    _name = 'feeding.hospital'
    _description = 'Hospital (MSSQL Foreign Table)'
    _auto = False  # Don't create table - use existing foreign table
    _table = 'hospitals'  # Map to PostgreSQL foreign table
    
    hospital_code = fields.Char(string='Hospital Code', readonly=True)
    hospital_name_en = fields.Char(string='Hospital Name (English)', readonly=True)
    hospital_name_ar = fields.Char(string='Hospital Name (Arabic)', readonly=True)
    database_name = fields.Char(string='Database Name', readonly=True)
    created_at = fields.Datetime(string='Created At', readonly=True)
    updated_at = fields.Datetime(string='Updated At', readonly=True)
    
    # Computed field for display
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('hospital_code', 'hospital_name_en')
    def _compute_display_name(self):
        for record in self:
            if record.hospital_code and record.hospital_name_en:
                record.display_name = f"[{record.hospital_code}] {record.hospital_name_en}"
            elif record.hospital_name_en:
                record.display_name = record.hospital_name_en
            else:
                record.display_name = 'Unknown Hospital'
    
    def name_get(self):
        """Override name_get to show code and name"""
        result = []
        for record in self:
            if record.hospital_code and record.hospital_name_en:
                name = f"[{record.hospital_code}] {record.hospital_name_en}"
            elif record.hospital_name_en:
                name = record.hospital_name_en
            else:
                name = record.hospital_name_ar
            result.append((record.id, name))
        return result
