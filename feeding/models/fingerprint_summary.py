from odoo import models, fields, api


class FingerprintSummary(models.Model):
    _name = 'feeding.fingerprint.summary'
    _description = 'Fingerprint Summary'
    _auto = False  # Don't create table - use existing foreign table
    """
    TODO: One of three options: try in order untill one succeeds:
    - Install rtlcss by 'npm install -g rtlcss' and try agian
    - switch to MSSQL table gnerated by sql job called : 'fingerprint_summary'
    - or even better calculate lines on the fly 
    """
    _table = 'v_fingerprint_summary_odoo'  # Map to local view with casted date
    _order = 'hospital_id asc'
    
    
    hospital_id = fields.Integer(string='Hospital ID', readonly=True) 
    badge_number = fields.Char(string='Badge Number', readonly=True)
    person_name = fields.Char(string='Person Name', readonly=True)
    check_times = fields.Char(string='Check Times', readonly=True)
    national_id = fields.Char(string='National ID', readonly=True)
    hospital_name_en = fields.Char(string='Hospital Name English', readonly= True)
    hospital_name_ar = fields.Char(string = 'Hospital Name Arabic', readonly=True)
    verify_code = fields.Char(string = 'Verify Code', readonly= True)
    verification_method = fields.Char(string = 'Verification Method', readonly=True)
    date_only = fields.Date(string='Date', readonly=True)
    
    
    # Computed fields
    
    
    
    
    @api.model
    def search(self, domain, offset=0, limit=None, order=None, count=False):
        """
        Override search to apply performance optimizations
        This affects ALL queries to this model
        """
        base_domain = domain or []
        
        # Add performance constraints to ALL queries
        optimized_domain = base_domain #+ [
            # Only query records from last 30 days
            #('create_date', '>=', fields.Date.add(fields.Date.today(), days=-30))
        #]
        
        # Enforce reasonable limits
        if not count and (limit is None or limit > 1000):
            safe_limit = min(limit or 1000, 1000)
        else:
            safe_limit = limit
            
        if count:
            return super().search_count(optimized_domain)
            
        return super().search(
            optimized_domain,
            offset=offset,
            limit=safe_limit,
            order=order
        )