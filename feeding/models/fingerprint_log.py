from odoo import models, fields, api


class FingerprintLog(models.Model):
    _name = 'feeding.fingerprint.log'
    _description = 'Fingerprint Log'
    # FDW configuration removed - Odoo now creates/manages this table
    # FDW foreign table 'fingerprint_logs_with_national_id' kept for ETL
    _order = 'check_time desc'
    
    # Legacy field kept for ETL/migration compatibility
    hospital_id = fields.Integer(string='Hospital ID (Legacy)', index=True)
    
    # Proper Many2one relations
    hospital_sector_id = fields.Many2one(
        'feeding.hospital.sector',
        string='Hospital Sector',
        ondelete='set null',
        index=True,
        help='Hospital sector where this fingerprint was recorded'
    )
    
    employee_id = fields.Many2one(
        'feeding.employee',
        string='Employee',
        ondelete='set null',
        index=True,
        help='Employee who recorded this fingerprint'
    )
    
    badge_number = fields.Char(string='Badge Number', index=True)
    person_name = fields.Char(string='Person Name', index=True)
    check_time = fields.Datetime(string='Check Time', index=True)
    check_type = fields.Char(string='Check Type',index=True)
    device_sn = fields.Char(string='Device Serial',index=True)
    created_at = fields.Datetime(string='Created At', default=fields.Datetime.now,index=True)
    updated_at = fields.Datetime(string='Updated At',index=True)
    national_id = fields.Char(string='National ID',index=True)
    verify_code = fields.Integer(string='Verification Code', index=True)

    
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
    
    # Display name for record identification
    display_name = fields.Char(compute='_compute_display_name', store=False)
    
    @api.depends('person_name', 'check_time')
    def _compute_display_name(self):
        """Compute display name for better record identification"""
        for record in self:
            check_time_str = record.check_time.strftime('%Y-%m-%d %H:%M') if record.check_time else 'N/A'
            record.display_name = f"{record.person_name} - {check_time_str}"

    
    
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
        if not count and (limit is None or limit > 2000):
            safe_limit = min(limit or 2000, 2000)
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
