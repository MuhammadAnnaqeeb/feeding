# -*- coding: utf-8 -*-
"""
Fingerprint Summary - generates summaries on the fly from fingerprint logs.
No longer depends on FDW view.
"""
from odoo import models, fields, api
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class FingerprintSummary(models.TransientModel):
    """
    Transient model that computes fingerprint summaries on the fly.
    Used for PDF reports and views - data is not stored permanently.
    """
    _name = 'feeding.fingerprint.summary'
    _description = 'Fingerprint Summary (Computed On-the-Fly)'
    _order = 'date_only desc, person_name'
    
    # Fields for summary display
    hospital_id = fields.Integer(string='Hospital ID')
    hospital_sector_id = fields.Many2one('feeding.hospital.sector', string='Hospital Sector')
    badge_number = fields.Char(string='Badge Number')
    person_name = fields.Char(string='Person Name')
    national_id = fields.Char(string='National ID')
    date_only = fields.Date(string='Date')
    check_times = fields.Char(string='Check Times', help='Comma-separated list of check times')
    first_check_in = fields.Datetime(string='First Check-in')
    last_check_out = fields.Datetime(string='Last Check-out')
    total_hours = fields.Float(string='Total Hours')
    check_count = fields.Integer(string='Check Count')
    
    # Hospital info
    hospital_name_en = fields.Char(string='Hospital Name (English)')
    hospital_name_ar = fields.Char(string='Hospital Name (Arabic)')
    verification_methods = fields.Char(string='Verification Methods')
    
    @api.model
    def generate_summary(self, hospital_ids=None, employee_ids=None, 
                         date_from=None, date_to=None, badge_numbers=None):
        """
        Generate fingerprint summaries on the fly from fingerprint logs.
        
        Args:
            hospital_ids: List of hospital IDs to filter (optional)
            employee_ids: List of employee IDs to filter (optional)
            date_from: Start date (optional, defaults to today)
            date_to: End date (optional, defaults to today)
            badge_numbers: List of badge numbers to filter (optional)
            
        Returns:
            List of summary dictionaries for report generation
        """
        FingerprintLog = self.env['feeding.fingerprint.log']
        
        # Default to today if no dates provided
        if not date_from:
            date_from = fields.Date.today()
        if not date_to:
            date_to = fields.Date.today()
        
        # Build domain for fingerprint logs
        domain = [
            ('check_time', '>=', datetime.combine(date_from, datetime.min.time())),
            ('check_time', '<=', datetime.combine(date_to, datetime.max.time())),
        ]
        
        if hospital_ids:
            domain.append(('hospital_id', 'in', hospital_ids))
        
        if badge_numbers:
            domain.append(('badge_number', 'in', badge_numbers))
        
        # Fetch all matching logs
        logs = FingerprintLog.search(domain, order='badge_number, check_time')
        
        if not logs:
            _logger.warning(f"No fingerprint logs found for domain: {domain}")
            return []
        
        # Group logs by (hospital_id, badge_number, date)
        summaries = {}
        for log in logs:
            date_key = log.check_time.date() if log.check_time else None
            if not date_key:
                continue
                
            key = (log.hospital_id, log.badge_number, date_key)
            
            if key not in summaries:
                summaries[key] = {
                    'hospital_id': log.hospital_id,
                    'badge_number': log.badge_number,
                    'person_name': log.person_name,
                    'national_id': log.national_id,
                    'date_only': date_key,
                    'check_times_list': [],
                    'first_check_in': log.check_time,
                    'first_check_in': log.check_time,
                    'last_check_out': log.check_time,
                    'verify_codes': set(),
                }
            
            summary = summaries[key]
            
            # Collect verify code
            if log.verify_code:
                summary['verify_codes'].add(log.verify_code)
            
            # Collect check times
            time_str = log.check_time.strftime('%H:%M') if log.check_time else ''
            if time_str:
                summary['check_times_list'].append(time_str)
            
            # Track first/last times
            if log.check_time < summary['first_check_in']:
                summary['first_check_in'] = log.check_time
            if log.check_time > summary['last_check_out']:
                summary['last_check_out'] = log.check_time
        
        # Process summaries and create result list
        result = []
        for key, summary in summaries.items():
            # Calculate total hours
            if summary['first_check_in'] and summary['last_check_out']:
                delta = summary['last_check_out'] - summary['first_check_in']
                total_hours = delta.total_seconds() / 3600
            else:
                total_hours = 0.0
            
            # Format check times as comma-separated string
            check_times = ', '.join(sorted(set(summary['check_times_list'])))
            
            # Get hospital info
            hospital_name_ar = ''
            hospital_name_en = ''
            if summary['hospital_id']:
                hospital_sector = self.env['feeding.hospital.sector'].browse(summary['hospital_id'])
                if hospital_sector.exists():
                    hospital_name_ar = hospital_sector.hospital_name_ar or ''
                    hospital_name_en = hospital_sector.hospital_name_en or ''
            
            # Process verification codes
            ver_methods = set()
            for code in summary['verify_codes']:
                if code == 15:
                    ver_methods.add('بصمة وجه')
                elif code == 1:
                    ver_methods.add('بصمة أصبع')
                else:
                    ver_methods.add('بصمة أخرى')
            
            verification_methods_str = ' - '.join(sorted(ver_methods))
            
            result.append({
                'hospital_id': summary['hospital_id'],
                'badge_number': summary['badge_number'],
                'person_name': summary['person_name'],
                'national_id': summary['national_id'],
                'date_only': summary['date_only'],
                'check_times': check_times,
                'first_check_in': summary['first_check_in'],
                'last_check_out': summary['last_check_out'],
                'total_hours': total_hours,
                'check_count': len(summary['check_times_list']),
                'hospital_name_ar': hospital_name_ar,
                'hospital_name_ar': hospital_name_ar,
                'hospital_name_en': hospital_name_en,
                'verification_methods': verification_methods_str,
            })
        
        # Sort by date and name
        result.sort(key=lambda x: (x['date_only'], x['person_name'] or ''))
        
        _logger.info(f"Generated {len(result)} fingerprint summaries")
        return result
    
    @api.model
    def generate_summary_for_report(self, hospital_id, badge_numbers, date_from, date_to):
        """
        Convenience method for PDF report generation.
        Returns transient records that can be used by QWeb templates.
        """
        summary_data = self.generate_summary(
            hospital_ids=[hospital_id] if hospital_id else None,
            badge_numbers=badge_numbers,
            date_from=date_from,
            date_to=date_to,
        )
        
        # Create transient records for the template
        records = self.env['feeding.fingerprint.summary']
        for data in summary_data:
            record = self.create({
                'hospital_id': data['hospital_id'],
                'badge_number': data['badge_number'],
                'person_name': data['person_name'],
                'national_id': data['national_id'],
                'date_only': data['date_only'],
                'check_times': data['check_times'],
                'first_check_in': data['first_check_in'],
                'last_check_out': data['last_check_out'],
                'total_hours': data['total_hours'],
                'check_count': data['check_count'],
                'hospital_name_ar': data.get('hospital_name_ar', ''),
                'hospital_name_ar': data.get('hospital_name_ar', ''),
                'hospital_name_en': data.get('hospital_name_en', ''),
                'verification_methods': data.get('verification_methods', ''),
            })
            records += record
        
        return records