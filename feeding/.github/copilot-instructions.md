# Copilot Instructions for Feeding Management Module

This guide helps AI agents understand the key aspects of the Feeding Management Module for Odoo 19.

## Architecture Overview

This is an Odoo module that integrates MSSQL fingerprint and hospital data through PostgreSQL Foreign Data Wrapper (FDW). Key components:

- **Data Flow**: MSSQL -> PostgreSQL FDW -> Odoo
- **Read-only Integration**: No direct writes to source MSSQL data
- **Foreign Tables**: `hospitals` and `fingerprint_logs` mapped via PostgreSQL FDW

## Development Environment

### Prerequisites
- PostgreSQL 14+ with `tds_fdw` extension
- Odoo 19.0
- MSSQL Server (source database)

### Key Files
- `models/hospital.py` - Hospital data mapping
- `models/fingerprint_log.py` - Fingerprint attendance records
- `__manifest__.py` - Module configuration and dependencies
- `db/*.sql` - MSSQL schema definitions

## Critical Patterns

1. **Foreign Table Models**
   ```python
   _auto = False  # Model maps to existing foreign table
   _table = 'hospitals'  # PostgreSQL foreign table name
   ```

2. **Read-only Fields**
   All model fields should be defined with `readonly=True` to prevent write attempts to foreign tables.

3. **No Table Creation**
   Models use `_auto = False` to prevent Odoo from creating database tables.

## Development Workflow

### Local Setup
```bash
# 1. Install the module
./odoo-bin -d DATABASE_NAME -i feeding

# 2. Update after changes
./odoo-bin -d DATABASE_NAME -u feeding
```

### Common Tasks
- Adding new fields: Map to existing MSSQL columns only
- Creating views: Always use read-only mode
- Testing: Verify data consistency with source MSSQL tables

## Integration Points

1. **PostgreSQL FDW Configuration**
   - Required user mappings in PostgreSQL
   - Foreign table definitions matching MSSQL schema

2. **MSSQL Tables**
   - `CHECKINOUT`: Fingerprint attendance logs
   - `USERINFO`: Employee/user data

## Best Practices

1. Always verify MSSQL schema changes don't break foreign table mappings
2. Use appropriate field types matching MSSQL data types
3. Implement proper error handling for FDW connection issues
4. Monitor query performance on large datasets

## Common Pitfalls

- Attempting to write to foreign tables
- Missing PostgreSQL FDW setup
- Incorrect user mappings
- Not handling MSSQL connection timeouts