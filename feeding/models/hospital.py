from odoo import models, fields, api


class Hospital(models.Model):
    _name = 'feeding.hospital'
    _description = 'Hospital (MSSQL Foreign Table)'
    _auto = False  # Don't create table - use existing foreign table
    _table = 'hospitals'  # Map to PostgreSQL foreign table
    
    # No hospital_code field - only id exists in the FDW table
    hospital_name_en = fields.Char(string='Hospital Name (English)', readonly=True)
    hospital_name_ar = fields.Char(string='Hospital Name (Arabic)', readonly=True)
    database_name = fields.Char(string='Database Name', readonly=True)
    created_at = fields.Datetime(string='Created At', readonly=True)
    updated_at = fields.Datetime(string='Updated At', readonly=True)
    
    # Computed field for display
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('hospital_name_en', 'hospital_name_ar')
    def _compute_display_name(self):
        for record in self:
            if record.hospital_name_ar:
                record.display_name = record.hospital_name_ar
            elif record.hospital_name_en:
                record.display_name = record.hospital_name_en
            else:
                record.display_name = f'Hospital {record.id}'
    
    def name_get(self):
        """Override name_get to show hospital name"""
        result = []
        for record in self:
            if record.hospital_name_ar:
                name = record.hospital_name_ar
            elif record.hospital_name_en:
                name = record.hospital_name_en
            else:
                name = f'Hospital {record.id}'
            result.append((record.id, name))
        return result

    # Fingerprint log relationship fields
    fingerprint_log_ids = fields.Many2many(
        'feeding.fingerprint.log',
        compute='_compute_fingerprint_log_ids',
        string='Fingerprint Logs'
    )
    
    fingerprint_log_count = fields.Integer(
        string='Fingerprint Logs',
        compute='_compute_fingerprint_log_count'
    )
    
    def _compute_fingerprint_log_ids(self):
        """Get fingerprint logs for this hospital"""
        for record in self:
            try:
                if record.id:
                    logs = self.env['feeding.fingerprint.log'].search([
                        ('hospital_id', '=', record.id)
                    ], order='check_time desc', limit=1000)
                    record.fingerprint_log_ids = logs
                else:
                    record.fingerprint_log_ids = self.env['feeding.fingerprint.log']
            except Exception:
                record.fingerprint_log_ids = self.env['feeding.fingerprint.log']
    
    def _compute_fingerprint_log_count(self):
        for record in self:
            count = self.env['feeding.fingerprint.log'].search_count([
                ('hospital_id', '=', record.id)
            ])
            record.fingerprint_log_count = count
    
    def action_view_filtered_logs_multi(self):
        """Open fingerprint logs for multiple selected hospitals"""
        hospital_ids = self.ids
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fingerprint Logs - Selected Hospitals',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_id', 'in', hospital_ids)],
            'context': {
                'search_default_group_hospital': 1,
            },
        }
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs filtered by this hospital"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.hospital_name_en or self.hospital_name_ar}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {
                'default_hospital_id': self.id,
                'search_default_this_week': 1,
            },
        }