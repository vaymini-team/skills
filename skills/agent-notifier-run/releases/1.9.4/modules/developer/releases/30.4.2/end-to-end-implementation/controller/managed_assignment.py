"""Managed startup entry. Does not modify standalone startup, grants or Git governance."""
from assignment_contract import authorize_record, inspect_package
from .startup_policy import StartupSelection
from .installation import VERSION


def managed_startup(assignment, expected, approved_pin, package_root, *, host_verified=False):
    errors=authorize_record(assignment,expected,approved_pin,host_verified=host_verified)
    if errors:raise ValueError('; '.join(errors))
    actual=inspect_package(package_root)
    if actual!=approved_pin or actual['version']!=VERSION:raise ValueError('loaded developer version/package mismatch')
    # The host independently verifies the user-selected FAST in the run record.
    # This only resolves startup, not delivery authority. Supervisor-managed tasks
    # must not be passed to the standalone full-release lifecycle controller.
    return StartupSelection(task_id=assignment['assignment_id'],session_id=assignment['session_id'],asked=True,response='FAST',user_response_verified=True,skill_version=VERSION,managed_assignment_bound=True)
