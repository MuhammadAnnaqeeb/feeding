from odoo import models, fields, api


class FingerprintLog(models.Model):
    _name = 'feeding.fingerprint.log'
    _description = 'Fingerprint Log (MSSQL Foreign Table)'
    _auto = False  # Don't create table - use existing foreign table
    _table = 'fingerprint_logs'  # Map to PostgreSQL foreign table
    _order = 'check_time desc'
    
    
    hospital_code = fields.Char(string='Hospital Code', readonly=True) 
    hospital_id = fields.Many2one('feeding.hospital', string='Hospital Code', readonly=True)
    badge_number = fields.Char(string='Badge Number', readonly=True)
    person_name = fields.Char(string='Person Name', readonly=True)
    check_time = fields.Datetime(string='Check Time', readonly=True)
    check_type = fields.Char(string='Check Type', readonly=True)
    device_sn = fields.Char(string='Device Serial', readonly=True)
    created_at = fields.Datetime(string='Created At', readonly=True)
    updated_at = fields.Datetime(string='Updated At', readonly=True)
    national_id = fields.Char(string='National ID', readonly=True)

    
    # Computed fields
    check_type_display = fields.Char(compute='_compute_check_type_display', string='Type')
    
    @api.depends('check_type')
    def _compute_check_type_display(self):
        type_map = {
            'I': 'Check In',
            'O': 'Check Out',
            'IN': 'Check In',
            'OUT': 'Check Out',
        }
        for record in self:
            record.check_type_display = type_map.get(
                record.check_type.upper() if record.check_type else '', 
                record.check_type or 'Unknown'
            )
    
    def name_get(self):
        """Override name_get for better display"""
        result = []
        for record in self:
            name = f"{record.person_name} - {record.check_time.strftime('%Y-%m-%d %H:%M') if record.check_time else 'N/A'}"
            result.append((record.id, name))
        return result


   