from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, AccessError


class FingerprintReportWizard(models.TransientModel):
    _name = 'feeding.fingerprint.report.wizard'
    _description = 'Fingerprint Report Generation Wizard'
    
    hospital_id = fields.Selection(
        selection='get_hospital_selection',
        string='Hospital',
        required=True,
        help='Select the hospital to generate report for'
    )
    
    hospital_name = fields.Char(
        string='Hospital Name',
        compute='_compute_hospital_name',
        readonly=True
    )
    
    employee_ids = fields.Many2many(
        'feeding.user',
        string='Employees',
        domain="[('id', 'in', allowed_employee_ids)]",
        help='Select specific employees. List is filtered by employees who have attendance logs in this hospital.'
    )
    
    allowed_employee_ids = fields.Many2many(
        'feeding.user',
        string='Allowed Employees',
        compute='_compute_allowed_employees',
        help='Technical field to filter employees based on hospital'
    )
    
    date_from = fields.Date(
        string='From Date',
        required=True,
        default=fields.Date.today,
        help='Start date for the report'
    )
    
    date_to = fields.Date(
        string='To Date',
        required=True,
        default=fields.Date.today,
        help='End date for the report'
    )
    
    @api.depends('hospital_id')
    def _compute_hospital_name(self):
        """Get hospital name from feeding.hospital foreign table"""
        for record in self:
            if record.hospital_id:
                hospital_id_int = int(record.hospital_id)
                #TODO: switch from SQL query to ORM
                self.env.cr.execute("""
                    SELECT hospital_name_ar, hospital_name_en 
                    FROM hospitals 
                    WHERE id = %s
                    LIMIT 1
                """, (hospital_id_int,))
                result = self.env.cr.fetchone()
                if result:
                    record.hospital_name = result[0] or result[1] or 'Unknown'
                else:
                    record.hospital_name = 'Unknown'
            else:
                record.hospital_name = ''

    @api.depends('hospital_id')
    def _compute_allowed_employees(self):
        """Filter employees based on hospital logs"""
        for record in self:
            if record.hospital_id:
                # Find employees who have logs in this hospital
                #TODO: switch from SQL query to ORM
                self.env.cr.execute("""
                    SELECT DISTINCT badge_number 
                    FROM fingerprint_logs 
                    WHERE hospital_id = %s
                """, (int(record.hospital_id),))
                badges = [r[0] for r in self.env.cr.fetchall()]
                
                #TODO: batch compute allowed employees
                # Find users with these badge numbers
                if badges:
                    employees = self.env['feeding.user'].search([('badge_number', 'in', badges)])
                    record.allowed_employee_ids = employees
                else:
                    record.allowed_employee_ids = False
            else:
                record.allowed_employee_ids = False
    
    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        """Validate date range"""
        for record in self:
            if record.date_from > record.date_to:
                raise ValidationError(_('Start date must be before or equal to end date'))
    
    def _check_user_permission(self):
        """Check if current user has permission to generate report for selected hospital"""
        self.ensure_one()
        
        # Admin and system users bypass permission checks
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            return True
        
        # Check if user has any permissions for this hospital
        permission_model = self.env['feeding.fingerprint.permission']
        allowed_hospitals = permission_model.get_allowed_hospitals(self.env.user.id)
        
        if int(self.hospital_id) not in allowed_hospitals:
            raise AccessError(_('You do not have permission to view fingerprint data for this hospital'))
        
        return True
    
    def _get_allowed_badge_numbers(self):
        """Get list of badge numbers the current user can view"""
        self.ensure_one()
        
        # Admin users can see all
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            return 'all'
        
        permission_model = self.env['feeding.fingerprint.permission']
        return permission_model.get_allowed_employees(self.env.user.id, int(self.hospital_id))
    
    def _get_report_data(self):
        """Fetch fingerprint summary data for the report"""
        self.ensure_one()
        
        # Check permissions
        self._check_user_permission()
        allowed_badges = self._get_allowed_badge_numbers()
        
        # Build domain for fingerprint summary query
        domain = [
            ('hospital_id', '=', int(self.hospital_id)),
            ('date_only', '>=', self.date_from),
            ('date_only', '<=', self.date_to),
        ]
        
        # Add badge number filter if not 'all'
        if allowed_badges != 'all':
            if self.employee_ids:
                # User specified specific employees
                requested_badges = self.employee_ids.mapped('badge_number')
                # Verify user has permission for requested badges
                for badge in requested_badges:
                    if badge not in allowed_badges:
                        raise AccessError(_(
                            'You do not have permission to view employee with badge number: %s'
                        ) % badge)
                domain.append(('badge_number', 'in', requested_badges))
            else:
                # Include all allowed employees
                domain.append(('badge_number', 'in', allowed_badges))
        elif self.employee_ids:
            # User is admin but specified specific employees
            requested_badges = self.employee_ids.mapped('badge_number')
            domain.append(('badge_number', 'in', requested_badges))
        
        # Query fingerprint summary
        summary_records = self.env['feeding.fingerprint.summary'].search(
            domain,
            order='badge_number, date_only',
            limit=1000  # Safety limit
        )
        
        return summary_records
    
    def action_generate_report(self):
        """Generate PDF report"""
        self.ensure_one()
        
        # Get report data
        report_data = self._get_report_data()
        
        if not report_data:
            raise ValidationError(_('No fingerprint data found for the selected criteria'))
        
        # Return report action
        return self.env.ref('feeding.action_fingerprint_attendance_report').report_action(
            self, 
            data={
                'hospital_id': int(self.hospital_id),
                'hospital_name': self.hospital_name,
                'date_from': self.date_from,
                'date_to': self.date_to,
                'printed_by': self.env.user.name,
                'printed_on': fields.Datetime.now(),
                'report_lines': report_data.ids,
            }
        )
    
    @api.model
    def get_hospital_selection(self):
        """Get list of hospitals the current user can access"""
        # Admin users can see all hospitals
        # TODO: switch from SQL query to ORM
        if self.env.user.has_group('base.group_system') or \
           self.env.user.has_group('feeding.group_fingerprint_admin'):
            self.env.cr.execute("""
                SELECT id, hospital_name_ar, hospital_name_en 
                FROM hospitals 
                ORDER BY hospital_name_ar
            """)
        else:
            # Get hospitals user has permissions for
            permission_model = self.env['feeding.fingerprint.permission']
            allowed_hospital_ids = permission_model.get_allowed_hospitals(self.env.user.id)
            
            if not allowed_hospital_ids:
                return []
            
            # TODO: switch from SQL query to ORM
            self.env.cr.execute("""
                SELECT id, hospital_name_ar, hospital_name_en 
                FROM hospitals 
                WHERE id = ANY(%s)
                ORDER BY hospital_name_ar
            """, (allowed_hospital_ids,))
        
        results = self.env.cr.fetchall()
        return [(str(r[0]), r[1] or r[2] or f'Hospital {r[0]}') for r in results]
