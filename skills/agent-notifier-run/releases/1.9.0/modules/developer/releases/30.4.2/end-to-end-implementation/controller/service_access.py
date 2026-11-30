"""Optional service-use guard; inputs must be verified by the host, not agent claims.
This is not a connector, permission grant, or substitute for operation-specific gates.
"""
APPROVED_SERVICES = frozenset({"slack", "github"})


def allowed(service: str, *, in_scope: bool, destination_verified: bool,
            host_permitted: bool, policy_permitted: bool, write: bool = False,
            read_only: bool = True, operation_authorized: bool = False,
            stopped: bool = False) -> bool:
    """Standing approval covers service use; writes require separate task coverage.
    policy_permitted includes all applicable operation gates, protections and costs.
    """
    return bool(service.strip().lower() in APPROVED_SERVICES
                and in_scope and destination_verified and host_permitted
                and policy_permitted and not stopped
                and (not write or (not read_only and operation_authorized)))
