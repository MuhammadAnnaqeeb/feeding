from odoo import models, fields, api

class User(models.Model):
    _name = 'feeding.user'
    _description = 'User'
    # FDW configuration removed - Odoo now creates/manages this table
    # FDW foreign table 'user_info' kept for ETL

    badge_number = fields.Char(string='Badge Number', readonly=True)
    person_name = fields.Char(string='Person Name', readonly=True)
    national_id = fields.Char(string='National ID', readonly=True)
    
    # Display name for record identification
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('badge_number', 'person_name')
    def _compute_display_name(self):
        """Compute display name for record identification"""
        for record in self:
            if record.person_name and record.badge_number:
                record.display_name = f"{record.person_name} ({record.badge_number})"
            elif record.person_name:
                record.display_name = record.person_name
            elif record.badge_number:
                record.display_name = record.badge_number
            else:
                record.display_name = f"User {record.id}"
    fingerprint_log_ids = fields.Many2many(
        'feeding.fingerprint.log',
        compute='_compute_fingerprint_log_ids',
        string='Fingerprint Logs'
    )
    
    fingerprint_log_count = fields.Integer(
        string='Fingerprint Logs',
        compute='_compute_fingerprint_log_count'
    )
    
    # Add these methods
    @api.depends('badge_number')
    def _compute_fingerprint_log_ids(self):
        """Get fingerprint logs for this user"""
        for record in self:
            if record.badge_number:
                logs = self.env['feeding.fingerprint.log'].search([
                    ('badge_number', '=', record.badge_number)
                ],  order='check_time desc')
                record.fingerprint_log_ids = logs
            else:
                record.fingerprint_log_ids = False
    
    def _compute_fingerprint_log_count(self):
        for record in self:
            count = self.env['feeding.fingerprint.log'].search_count([
                ('badge_number', '=', record.badge_number)
            ])
            record.fingerprint_log_count = count
    
    def action_view_filtered_logs_multi(self):
        """Open fingerprint logs for multiple selected users"""
        badge_numbers = self.mapped('badge_number')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fingerprint Logs - Selected Users',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('badge_number', 'in', badge_numbers)],
            'context': {
                'search_default_group_user': 1,
            },
        }
    
    def action_view_fingerprint_logs(self):
        """Open fingerprint logs filtered by this user"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Fingerprint Logs - {self.person_name}',
            'res_model': 'feeding.fingerprint.log',
            'view_mode': 'list,form',
            'domain': [('badge_number', '=', self.badge_number)],
            'context': {
                'default_badge_number': self.badge_number,
                'search_default_this_week': 1,
            },
        }
