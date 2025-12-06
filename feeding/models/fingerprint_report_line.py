from odoo import models, fields

class FingerprintReportLine(models.TransientModel):
    _name = 'feeding.fingerprint.report.line'
    _description = 'Fingerprint Report Line'

    wizard_id = fields.Many2one('feeding.fingerprint.report.wizard', string='Wizard')
    badge_number = fields.Char(string='Badge Number')
    person_name = fields.Char(string='Person Name')
    national_id = fields.Char(string='National ID')
    date_only = fields.Date(string='Date')
    check_times = fields.Char(string='Check Times')
    """
    TODO: expand on defining check times, 
    it sould aggregate check times from the same day for same employee and hospital
    """