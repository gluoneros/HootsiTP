from datetime import date
from decimal import Decimal, InvalidOperation

from ..models import Category, CategoryField


class AttributeValidationError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


def validate_field_value(field: CategoryField, value: object) -> object:
    if value is None:
        if field.required:
            raise AttributeValidationError(field.key, f"{field.key} is required")
        return None

    valid = False
    if field.type == "text":
        valid = isinstance(value, str) and (not field.required or bool(value.strip()))
    elif field.type == "number":
        if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
            try:
                valid = Decimal(str(value)).is_finite()
            except (InvalidOperation, ValueError):
                valid = False
    elif field.type == "date":
        if isinstance(value, str):
            try:
                parsed = date.fromisoformat(value)
                valid = parsed.isoformat() == value
            except ValueError:
                valid = False
    elif field.type == "boolean":
        valid = isinstance(value, bool)
    elif field.type == "select":
        valid = value in (field.options or [])

    if not valid:
        raise AttributeValidationError(field.key, f"Invalid value for {field.key}")
    return value


def validate_item_attributes(
    category: Category,
    incoming: dict | None,
    *,
    existing: dict | None = None,
) -> dict:
    if not isinstance(incoming, dict):
        raise AttributeValidationError("attributes", "attributes must be an object")

    result = dict(existing or {})
    fields = {field.key: field for field in category.fields}
    for key in incoming:
        field = fields.get(key)
        if field is not None and not field.active:
            raise AttributeValidationError(key, f"{key} is inactive")
    result.update(incoming)

    for key, field in fields.items():
        if not field.active:
            continue
        if key not in result:
            if field.required:
                raise AttributeValidationError(key, f"{key} is required")
            continue
        result[key] = validate_field_value(field, result[key])
    return result
