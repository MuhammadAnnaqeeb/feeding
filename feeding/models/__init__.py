# -*- coding: utf-8 -*-
# Model imports - order matters for dependencies

# Base/parent models first
from . import sector
from . import hospital
from . import hospital_sector
from . import employee

# Fingerprint models
from . import fingerprint_log
from . import fingerprint_summary
from . import fingerprint_permission
from . import fingerprint_report_wizard
from . import fingerprint_report_abstract
from . import fingerprint_report_line
from . import attendance_calculator
from . import res_users
# Feeding models
from . import food_order
from . import order_permission
from . import roster
from . import roster_permission

# Legacy model kept for backward compatibility during migration
# TODO: Remove after migration is complete
from . import user
