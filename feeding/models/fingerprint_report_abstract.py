from odoo import models, api, _
from odoo.exceptions import UserError

class FingerprintReportAbstract(models.AbstractModel):
    _name = 'report.feeding.fingerprint_report_template'
    _description = 'Fingerprint Attendance Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        """
        Custom report parser to ensure data is correctly passed to the template
        """
        # If docids is empty but we have data, we might be operating in a wizard-less mode
        # but here we expect docids to be the wizard ID.
        
        docs = self.env['feeding.fingerprint.report.wizard'].browse(docids)
        
        return {
            'doc_ids': docids,
            'doc_model': 'feeding.fingerprint.report.wizard',
            'docs': docs,
            'data': data,
            'data_dict': data,
        }
