"""Auto-import all rule modules so their @register_rule decorators run."""

from app.rules import (  # noqa: F401
    contact_rules,
    bullet_rules,
    formatting_rules,
    structure_rules,
)
