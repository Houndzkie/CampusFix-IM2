from django.db.models import Case, IntegerField, Value, When


def repair_request_ordering():
    return (
        Case(
            When(priority="urgent", then=Value(0)),
            When(priority="high", then=Value(1)),
            When(priority="medium", then=Value(2)),
            When(priority="low", then=Value(3)),
            default=Value(4),
            output_field=IntegerField(),
        ),
        "created_at",
        "request_id",
    )


def order_repair_requests(queryset):
    return queryset.order_by(*repair_request_ordering())
