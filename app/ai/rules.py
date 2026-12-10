from app.ai.schemas import Issue

# Steps where the reply goes to the customer, because they have to check or send something first.
CUSTOMER_STEPS = {"troubleshoot", "ask-details"}

# Warranty in months. Prime products get 24 months, everything else 18.
WARRANTY_MONTHS = {"powerbank-prime-20k": 24}
DEFAULT_WARRANTY_MONTHS = 18

# Products that have more than one port, and the one with wireless charging.
MULTI_PORT = {"charger-65w", "powerbank-prime-20k"}
WIRELESS = {"powerbank-maggo-10k"}


def resolve_issue(issue: Issue) -> str:
    """Decide the next step for a reported problem. The model reports, Python decides."""
    step = next_step(issue)
    if step not in CUSTOMER_STEPS | {"escalate"} and not issue.order_number:
        return "ask-details"
    return step


def next_step(issue: Issue) -> str:
    # Damage on arrival and missing items are handled by a person.
    if issue.problem in {"damaged-on-arrival", "missing-item"}:
        return "escalate"

    # These problems only make sense for some products. Anything else is unexpected.
    if issue.problem == "wireless-not-working" and issue.product not in WIRELESS:
        return "escalate"
    if issue.problem == "port-not-working" and issue.product not in MULTI_PORT:
        return "escalate"

    # Fault reports: the customer tries the troubleshooting steps first.
    if not issue.troubleshooting_done:
        return "troubleshoot"
    if issue.months_since_delivery is None:
        return "ask-details"

    # Then the warranty decides.
    warranty = WARRANTY_MONTHS.get(issue.product, DEFAULT_WARRANTY_MONTHS)
    if issue.months_since_delivery <= warranty:
        return "replacement"
    return "escalate"  # out of warranty: a person answers