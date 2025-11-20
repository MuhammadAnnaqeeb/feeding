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

 
    # Add this new field
    fingerprint_log_ids = fields.Many2many(
        'feeding.fingerprint.log',
        compute='_compute_fingerprint_log_ids',
        string='Fingerprint Logs'
    )
    
    fingerprint_log_count = fields.Integer(
        string='Fingerprint Logs',
        compute='_compute_fingerprint_log_count'
    )
    
    @api.depends('hospital_code')
    def _compute_fingerprint_log_ids(self):
        """Get fingerprint logs for this hospital"""
        for record in self:
            try:
                if record.hospital_code:
                    
                    logs = self.env['feeding.fingerprint.log'].search([
                        ('hospital_code', '=', record.hospital_code)
                    ], order='check_time desc', limit=1000)  # Add limit to prevent performance issues
                    record.fingerprint_log_ids = logs
                else:
                    record.fingerprint_log_ids = self.env['feeding.fingerprint.log']
            except Exception as e:
                _logger.error("Error computing fingerprint_log_ids for hospital %s: %s", record.hospital_code, str(e))
                record.fingerprint_log_ids = self.env['feeding.fingerprint.log']
    
    def _compute_fingerprint_log_count(self):
        for record in self:
            count = self.env['feeding.fingerprint.log'].search_count([
                ('hospital_code', '=', record.hospital_code)
            ])
            record.fingerprint_log_count = count
    
    def action_view_filtered_logs_multi(self):
        """Open fingerprint logs for multiple selected hospitals"""
        hospital_codes = self.mapped('hospital_code')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fingerprint Logs - Selected Hospitals',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_code', 'in', hospital_codes)],
            'context': {
                'search_default_group_hospital': 1,
            },
        }
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs filtered by this hospital"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.hospital_name_en}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_code', '=', self.hospital_code)],
            'context': {
                'default_hospital_code': self.hospital_code,
                'search_default_this_week': 1,
            },
        }