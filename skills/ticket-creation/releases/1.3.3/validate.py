"""Structural checks only. Usage: python validate.py tickets.json."""
import json
import sys
import unicodedata

FIELDS = ("title", "problem", "change needed", "done when")
PLACEHOLDERS = {"tbd", "todo", "tba", "n/a", "na", "none", "null", "placeholder", "to be determined", "to be added", "to be confirmed", "fill in", "insert text here"}


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def is_placeholder(value):
    normalized = normalize(value).strip(" .!?-_:;[]{}()<>*`\u2013\u2014")
    return not normalized or normalized in PLACEHOLDERS


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def validate(tickets):
    if not isinstance(tickets, list) or not tickets:
        return ["Expected a nonempty ticket array"]
    errors, seen_titles, seen_requirements = [], set(), set()
    for i, ticket in enumerate(tickets, 1):
        if not isinstance(ticket, dict) or set(ticket) != set(FIELDS) or any(
            not isinstance(v, str) or not v.strip() for v in ticket.values()
        ):
            errors.append(f"Ticket {i}: exactly four nonempty text fields required")
            continue
        for field in FIELDS:
            if is_placeholder(ticket[field]):
                errors.append(f"Ticket {i}: placeholder-only field: {field}")
        title = normalize(ticket["title"])
        requirements = tuple(normalize(ticket[field]) for field in FIELDS[1:])
        if title in seen_titles:
            errors.append(f"Ticket {i}: duplicate title")
        if requirements in seen_requirements:
            errors.append(f"Ticket {i}: identical normalized requirements; consolidate or clarify scope")
        seen_titles.add(title)
        seen_requirements.add(requirements)
    return errors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        errors = ["Usage: python validate.py tickets.json"]
    else:
        try:
            with open(argv[0], encoding="utf-8-sig") as f:
                errors = validate(json.load(f, object_pairs_hook=unique_object))
        except (OSError, ValueError, RecursionError) as exc:
            errors = [str(exc)]
    print("\n".join(errors) if errors else "PASS: structure only; semantic and publication checks still required")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
