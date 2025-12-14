# -*- coding: utf-8 -*-
"""
Attendance Calculator model for calculating employee attendance and meal eligibility.

Rules implemented based on modification_plan.md:
- Day shifts: 6h (8:00 AM - 2:00 PM), 9h (8:30 AM - 5:00 PM), 12h (8:30 AM - 8:00 PM)
- Night shift: 12h (8:00 PM - 8:00 AM)
- Daily employees: 30 min grace period daily, 5 excuses/month for extra 15 min late
- Primary employees: 45 min grace period daily, 1-3 hour late/early counting
- Absence calculation: every 6 late/early hours = 1 absence day
"""
from odoo import models, fields, api
from datetime import datetime, timedelta, time


class AttendanceCalculator(models.Model):
    _name = 'feeding.attendance.calculator'
    _description = 'Attendance Calculator'
    _order = 'date desc, employee_id'
    
    employee_id = fields.Many2one(
        'feeding.employee',
        string='Employee',
        required=True,
        ondelete='cascade'
    )
    
    date = fields.Date(
        string='Date',
        required=True,
        default=fields.Date.today
    )
    
    # Shift configuration
    shift_type = fields.Selection([
        ('day_6h', 'Day Shift (6 hours)'),
        ('day_9h', 'Day Shift (9 hours)'),
        ('day_12h', 'Day Shift (12 hours)'),
        ('night_12h', 'Night Shift (12 hours)'),
        ('24h', 'Whole Day Shift (24 hours)')
    ], string='Shift Type')
    
    # Attendance times from fingerprint logs
    first_check_in = fields.Datetime(
        string='First Check-in',
        compute='_compute_attendance_times',
        store=True
    )
    
    last_check_out = fields.Datetime(
        string='Last Check-out',
        compute='_compute_attendance_times',
        store=True
    )
    
    # Calculated attendance
    total_hours = fields.Float(
        string='Total Hours',
        compute='_compute_total_hours',
        store=True,
        help='Total attendance hours for the day'
    )
    
    required_hours = fields.Float(
        string='Required Hours',
        compute='_compute_required_hours',
        store=True,
        help='Required hours based on shift type'
    )
    
    # Late/Early calculations
    late_minutes = fields.Integer(
        string='Late Minutes',
        compute='_compute_late_early',
        store=True,
        help='Minutes late from shift start'
    )
    
    early_minutes = fields.Integer(
        string='Early Minutes',
        compute='_compute_late_early',
        store=True,
        help='Minutes left early before shift end'
    )
    
    late_hours_counted = fields.Float(
        string='Late Hours Counted',
        compute='_compute_late_hours_counted',
        store=True,
        help='Hours to count toward absence (for primary employees: 1-3 hours)'
    )

    early_hours_counted = fields.Float(
        string='Early Hours Counted',
        compute='_compute_early_hours_counted',
        store=True,
        help='Hours to count toward absence (for primary employees: 1-3 hours)'
    )

    
    # Excuses (for daily employees)
    excuse_used = fields.Boolean(
        string='Excuse Used',
        default=False,
        help='True if a 15-minute excuse was used for this day',
        store=False
    )
    
    # Meal eligibility
    eligible_for_meal = fields.Boolean(
        string='Eligible for Meal',
        compute='_compute_meal_eligibility',
        store=True
    )
    
    meal_eligibility_reason = fields.Char(
        string='Eligibility Reason',
        compute='_compute_meal_eligibility',
        store=True
    )
    
    # Absence tracking
    absence_day_fraction = fields.Float(
        string='Absence Day Fraction',
        compute='_compute_absence_fraction',
        store=True,
        help='Fraction of absence day (e.g., 0.5 = half day absent)'
    )
    
    is_punished= fields.Boolean(string="Punished For Day.",store=True, default=False)

    
    active = fields.Boolean(default=True)
    
    _sql_constraints = [
        ('employee_date_unique', 'unique(employee_id, date)',
         'Only one attendance record per employee per day!'),
    ]
    
    # ==================== Shift Time Constants ====================
    
    # Day shift times
    DAY_SHIFT_START = time(8, 00)  # 8:30 AM
    DAY_SHIFT_END_6H = time(14, 0)  # 2:00 PM (6 hours)
    DAY_SHIFT_END_9H = time(17, 0)  # 5:00 PM (9 hours)
    DAY_SHIFT_END_12H = time(20, 0)  # 8:00 PM (12 hours)
    
    # Night shift times
    NIGHT_SHIFT_START = time(20, 00)  # 8:30 PM
    NIGHT_SHIFT_END = time(8, 0)  # 8:00 AM next day
    
    # Grace periods
    DAILY_EMPLOYEE_GRACE_MINUTES = 30
    PRIMARY_EMPLOYEE_GRACE_MINUTES = 45
    DAILY_EMPLOYEE_EXTRA_GRACE_MINUTES = 15
    DAILY_EMPLOYEE_MAX_EXCUSES_PER_MONTH = 5
    
    # ==================== Compute Methods ====================
    
    @api.depends('employee_id', 'date')
    def _compute_attendance_times(self):
        """Get first check-in and last check-out from fingerprint logs."""
        #TODO: Check if this works on night shifts
        for record in self:
            if not record.employee_id or not record.date:
                record.first_check_in = False
                record.last_check_out = False
                continue
            
            if record.shift_type not in ['24h', 'night_12h']:
                # Get all fingerprint logs for this employee on this date
                logs = self.env['feeding.fingerprint.log'].search([
                    ('badge_number', '=', record.employee_id.badge_number),
                    ('check_time', '>=', datetime.combine(record.date, time.min)),
                    ('check_time', '<=', datetime.combine(record.date, time.max)),
                ], order='check_time')
            elif record.shift_type == '24h':
                logs = self.env['feeding.fingerprint.log'].search([
                    ('badge_number', '=', record.employee_id.badge_number),
                    ('check_time', '>=', datetime.combine(record.date, time.min)),
                    ('check_time', '<=', datetime.combine(record.date+timedelta(days=1), time.max)),
                ], order='check_time')
            else:
                logs = self.env['feeding.fingerprint.log'].search([
                    ('badge_number', '=', record.employee_id.badge_number),
                    ('check_time', '>=', datetime.combine(record.date, time.min+timedelta(hours=12))),
                    ('check_time', '<=', datetime.combine(record.date+timedelta(days=1), time.max)),
                ], order='check_time')

            
            if logs:
                record.first_check_in = logs[0].check_time
                record.last_check_out = logs[-1].check_time
            else:
                record.first_check_in = False
                record.last_check_out = False
    
    @api.depends('first_check_in', 'last_check_out')
    def _compute_total_hours(self):
        """Calculate total attendance hours."""
        for record in self:
            if record.first_check_in and record.last_check_out:
                delta = record.last_check_out - record.first_check_in
                record.total_hours = delta.total_seconds() / 3600
            else:
                record.total_hours = 0.0
    
    # TODO: remove this function. Shift type will be provided in roaster
    @api.depends('total_hours', 'first_check_in')
    def _compute_shift_type(self):
        """Determine shift type based on check-in time and duration."""
        for record in self:
            if not record.first_check_in:
                record.shift_type = False
                continue
            
            check_in_time = record.first_check_in.time()
            
            # Night shift if checked in between 6 PM and midnight
            if check_in_time >= time(18, 0) or check_in_time < time(6, 0):
                record.shift_type = 'night_12h'
            # Day shift - determine by expected duration
            elif record.total_hours >= 10:
                record.shift_type = 'day_12h'
            elif record.total_hours >= 7:
                record.shift_type = 'day_9h'
            else:
                record.shift_type = 'day_6h'
    
    @api.depends('shift_type')
    def _compute_required_hours(self):
        """Get required hours based on shift type."""
        hours_map = {
            'day_6h': 6.0,
            'day_9h': 9.0,
            'day_12h': 12.0,
            'night_12h': 12.0,
            '24h': 24.0
        }
        for record in self:
            record.required_hours = hours_map.get(record.shift_type, 0.0)
    
    @api.depends('first_check_in', 'last_check_out', 'shift_type', 'employee_id')
    def _compute_late_early(self):
        """Calculate late arrival and early departure minutes."""
        for record in self:
            record.late_minutes = 0
            record.early_minutes = 0
            
            if not record.first_check_in or not record.shift_type:
                continue
            
            check_in_time = record.first_check_in.time()
            
            # Determine expected shift start based on shift type
            if record.shift_type == 'night_12h':
                expected_start = self.NIGHT_SHIFT_START
            else:
                expected_start = self.DAY_SHIFT_START
            
            # Calculate late minutes
            if check_in_time > expected_start:
                late_delta = datetime.combine(record.date, check_in_time) - \
                            datetime.combine(record.date, expected_start)
                record.late_minutes = int(late_delta.total_seconds() / 60)
            
            # Calculate early departure (if last_check_out exists)
            if record.last_check_out:
                check_out_time = record.last_check_out.time()
                
                # Determine expected shift end
                if record.shift_type == 'night_12h':
                    expected_end = self.NIGHT_SHIFT_END
                elif record.shift_type == 'day_12h':
                    expected_end = self.DAY_SHIFT_END_12H
                elif record.shift_type == 'day_9h':
                    expected_end = self.DAY_SHIFT_END_9H
                else:
                    expected_end = self.DAY_SHIFT_END_6H
                
                if check_out_time < expected_end:
                    early_delta = datetime.combine(record.date, expected_end) - \
                                 datetime.combine(record.date, check_out_time)
                    record.early_minutes = int(early_delta.total_seconds() / 60)
    
    @api.depends('late_minutes', 'early_minutes', 'employee_id')
    def _compute_late_hours_counted(self):
        """
        Calculate late hours for primary employees.
        Rules: 8:45-9 = 1 hour, 9-10 = 2 hours, 10-11 = 3 hours
        Same for early departure.
        """
        for record in self:
            if not record.employee_id or record.employee_id.employee_type != 'primary':
                record.late_hours_counted = 0.0
                continue
            
            record.late_minutes -= self.PRIMARY_EMPLOYEE_GRACE_MINUTES
            record.early_hours_counted=0.0 # intialize in case of loop continue
            
            # These are the rules early minutes hour excuses are counted alone 
            # and late minutes hour excuses are counted alone
            # Convert to hours (rounded up to nearest hour, max 3)
            if record.late_minutes<= 00:
                record.late_hours_counted = 0.0
            elif record.late_minutes <= 15:
                record.late_hours_counted = 1.0
            elif record.late_minutes <= 75:
                record.late_hours_counted = 2.0
            elif record.late_minutes <=135:
                record.late_hours_counted = 3.0
            else: # whole day is off
                record.late_hours_counted = 6.0
                record.is_punished=True
                continue

            if record.early_minutes <=15:
                record.early_hourse=0.0
            elif record.early_minutes<=60:
                record.early_hours_counted = 1.0
            elif record.early_minutes <= 120:
                record.early_hours_counted = 2.0
            elif record.early_miutes <= 180:
                record.early_hours_counted=3.0
            else:
                record.early_hours_counted=6.0
                record.late_hours_counted=0.0 # avoid double punishment
                record.is_punished = True

            if record.late_hours_counted + record.early_hours_counted > 3:
                record.early_hours_counted=6.0
                record.late_hours_counted=0.0
                record.is_punished=True

    
    @api.depends('late_hours_counted')
    def _compute_absence_fraction(self):
        """Calculate absence day fraction (6 hours = 1 day)."""
        for record in self:
            record.absence_day_fraction = (record.early_hours_counted + record.late_hours_counted)/ 6.0
    
    @api.depends('total_hours', 'employee_id', 'shift_type', 'late_minutes', 'excuse_used')
    def _compute_meal_eligibility(self):
        """
        Determine if employee is eligible for a meal.
        
        Rules:
        - 12 hours or more: eligible
        - Daily employees: 5 excuses/month for 15 min late
        - Primary employees: 15 min grace period
        """
        for record in self:
            record.eligible_for_meal = False
            record.meal_eligibility_reason = ''
            
            if not record.employee_id:
                record.meal_eligibility_reason = 'No employee'
                continue
            
            emp_type = record.employee_id.employee_type
            
            # 12+ hours attendance = always eligible
            if record.total_hours >= 12:
                record.eligible_for_meal = True
                record.meal_eligibility_reason = f'Full attendance ({record.total_hours:.1f}h)'
                continue
            
            # Check minimum hours based on shift
            if record.total_hours < 12:
                # Check grace period
                if emp_type == 'primary':
                    if record.late_minutes <= self.PRIMARY_EMPLOYEE_GRACE_MINUTES and not record.is_punished:
                        record.eligible_for_meal = True
                        record.meal_eligibility_reason = 'Primary employee grace period'
                        continue
                elif emp_type == 'daily':
                    if record.late_minutes <= 30  or(record.late_minutes <=45 and record.excuse_used):
                        record.eligible_for_meal = True
                        record.meal_eligibility_reason = 'Daily employee excuse used'
                        continue
                    else:
                        record.is_punished=True
                        
                
                record.meal_eligibility_reason = f'Insufficient hours ({record.total_hours:.1f}h < {record.required_hours:.1f}h)'
            
    
    # ==================== Monthly Excuse Tracking ====================
    
    @api.model
    def get_monthly_excuses_used(self, employee_id, year, month):
        """Get number of excuses used by an employee in a month."""
        start_date = datetime(year, month, 1).date()
        if month == 12:
            end_date = datetime(year + 1, 1, 1).date() - timedelta(days=1)
        else:
            end_date = datetime(year, month + 1, 1).date() - timedelta(days=1)
        
        return self.search_count([
            ('employee_id', '=', employee_id),
            ('date', '>=', start_date),
            ('date', '<=', end_date),
            ('excuse_used', '=', True),
        ])
    
    def use_excuse(self):
        """Mark this day as using an excuse (for daily employees)."""
        for record in self:
            if record.employee_id.employee_type != 'daily':
                continue
            
            # Check if excuses available
            excuses_used = self.get_monthly_excuses_used(
                record.employee_id.id,
                record.date.year,
                record.date.month
            )
            
            if excuses_used < self.DAILY_EMPLOYEE_MAX_EXCUSES_PER_MONTH:
                record.excuse_used = True
                # Update employee's monthly counter
                record.employee_id.monthly_excuses_used = excuses_used + 1
