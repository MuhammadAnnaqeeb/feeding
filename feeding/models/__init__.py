# -*- coding: utf-8 -*-
# Model imports - order matters for dependencies

# Base/parent models first
from . import sector
from . import hospital
from . import hospital_sector
from . import employee

# Models that depend on the above
from . import fingerprint_log
from . import fingerprint_summary
from . import fingerprint_permission
from . import fingerprint_report_wizard
from . import fingerprint_report_line
from . import attendance_calculator

# Legacy model kept for backward compatibility during migration
# TODO: Remove after migration is complete
from . import user
