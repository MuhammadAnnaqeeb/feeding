# -*- coding: utf-8 -*-
"""
Food Order model for meal ordering system.
Uses Egypt timezone (Africa/Cairo) for shift calculations.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, time
import pytz

# Egypt timezone
EGYPT_TZ = pytz.timezone('Africa/Cairo')

# Shift boundaries (Egypt time)
DAY_SHIFT_START = time(8, 0)  # 8:00 AM
DAY_SHIFT_END = time(20, 0)   # 8:00 PM
NIGHT_SHIFT_START = time(20, 0)  # 8:00 PM
NIGHT_SHIFT_END = time(8, 0)     # 8:00 AM next day

# Meal prices (EGP)
MEAL_PRICE_COOKED = 160
MEAL_PRICE_DRY = 140


class FoodOrder(models.Model):
    _name = 'feeding.food.order'
    _description = 'Food Order'
    _order = 'order_date desc, create_date desc'
    _rec_name = 'display_name'
    
    employee_id = fields.Many2one(
        'feeding.employee',
        string='Employee',
        required=True,
        ondelete='cascade'
    )
    
    hospital_sector_id = fields.Many2one(
        'feeding.hospital.sector',
        string='Hospital Sector',
        related='employee_id.hospital_sector_id',
        store=True
    )
    
    order_date = fields.Date(
        string='Order Date',
        required=True,
        default=fields.Date.today,
        index=True
    )
    
    shift_type = fields.Selection([
        ('day', 'Day Shift (8 AM - 8 PM)'),
        ('night', 'Night Shift (8 PM - 8 AM)')
    ], string='Shift', required=True, default='day')
    
    meal_type = fields.Selection([
        ('cooked', 'Cooked Food (وجبة مطبوخة)'),
        ('dry', 'Dry Food (وجبة جافة)'),
        ('christian_fasting', 'Christian Fasting (وجبة صيامي)')
    ], string='Meal Type', required=True)
    
    meal_price = fields.Float(
        string='Meal Price (EGP)',
        compute='_compute_meal_price',
        store=True
    )
    
    ordered_by_id = fields.Many2one(
        'res.users',
        string='Ordered By',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    order_datetime = fields.Datetime(
        string='Order Time',
        default=fields.Datetime.now,
        readonly=True
    )
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ordered', 'Ordered'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='ordered', required=True, index=True)
    
    # Eligibility tracking
    is_eligible = fields.Boolean(
        string='Is Eligible',
        default=True,
        help='Whether employee deserves this meal based on attendance'
    )
    
    eligibility_reason = fields.Text(
        string='Eligibility Reason',
        help='Reason why employee is/is not eligible'
    )
    
    exception_class = fields.Selection([
        ('disabled', 'Disabled Employee (1h grace)'),
        ('disabled_child', 'Disabled Child (1h grace)'),
        ('breastfeeding', 'Breastfeeding (1h grace)'),
        ('pregnant', 'Pregnant 6+ months (1h grace)'),
        ('sunday_christian', 'Sunday Christian Prayer (2h)'),
        ('permission', 'Day/Night Permission (1-3h)'),
        ('special_unit', 'Special Unit (MRI/CT/Radiology)'),
        ('hazard_unit', 'Hazard Unit (Laundry/Sterilization/etc)')
    ], string='Exception Class')
    
    confirmed_by_id = fields.Many2one(
        'res.users',
        string='Confirmed By',
        readonly=True
    )
    
    confirmed_datetime = fields.Datetime(
        string='Confirmed At',
        readonly=True
    )
    
    display_name = fields.Char(
        compute='_compute_display_name',
        store=True
    )
    
    active = fields.Boolean(default=True)
    
    _sql_constraints = [
        ('employee_date_shift_unique', 
         'unique(employee_id, order_date, shift_type)',
         'Only one order per employee per shift per day!')
    ]
    
    @api.depends('employee_id', 'order_date', 'shift_type')
    def _compute_display_name(self):
        for record in self:
            shift_label = dict(self._fields['shift_type'].selection).get(record.shift_type, '')
            record.display_name = f"{record.employee_id.person_name or 'Unknown'} - {record.order_date} ({shift_label})"
    
    @api.depends('meal_type')
    def _compute_meal_price(self):
        for record in self:
            if record.meal_type == 'cooked':
                record.meal_price = MEAL_PRICE_COOKED
            elif record.meal_type in ('dry', 'christian_fasting'):
                record.meal_price = MEAL_PRICE_DRY
            else:
                record.meal_price = 0
    
    @api.model
    def _get_default_meal_type(self, shift_type):
        """Get default meal type based on shift."""
        if shift_type == 'night':
            return 'dry'
        return 'cooked'
    
    @api.model
    def get_current_shift(self):
        """Determine current shift based on Egypt timezone."""
        now_utc = datetime.now(pytz.UTC)
        now_egypt = now_utc.astimezone(EGYPT_TZ)
        current_time = now_egypt.time()
        
        if DAY_SHIFT_START <= current_time < DAY_SHIFT_END:
            return 'day'
        return 'night'
    
    @api.constrains('order_date', 'shift_type', 'employee_id')
    def _check_duplicate_order(self):
        """Ensure only one order per employee per shift."""
        for record in self:
            existing = self.search([
                ('employee_id', '=', record.employee_id.id),
                ('order_date', '=', record.order_date),
                ('shift_type', '=', record.shift_type),
                ('id', '!=', record.id),
                ('state', '!=', 'cancelled')
            ])
            if existing:
                raise ValidationError(_(
                    'Employee %s already has an order for the %s shift on %s'
                ) % (record.employee_id.person_name, record.shift_type, record.order_date))
    
    def action_confirm(self):
        """Cooking admin confirms the order."""
        for record in self:
            record.write({
                'state': 'confirmed',
                'confirmed_by_id': self.env.user.id,
                'confirmed_datetime': fields.Datetime.now()
            })
    
    def action_cancel(self):
        """Cancel the order."""
        self.write({'state': 'cancelled'})
    
    def action_reset_draft(self):
        """Reset to draft state."""
        self.write({
            'state': 'draft',
            'confirmed_by_id': False,
            'confirmed_datetime': False
        })
