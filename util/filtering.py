from django.db.models import Q



LOOKUP_TYPES = {
    'iexact': '__iexact',
    'contains': '__contains',
    'istartswith': '__istartswith',
    'iregex': '__iregex',
    # 'search': '__search',
}


def dynamic_filter(queryset, search_val_dict):
    filter_conditions = Q()

    for field_name, search_val in search_val_dict.items():
        search_val = int(search_val) if search_val.isnumeric() else search_val.strip()

        if search_val:
            # Apply all lookups to the field
            for lookup_type in LOOKUP_TYPES.values():
                filter_conditions |= Q(**{f"{field_name}{lookup_type}": search_val})

    return queryset.filter(filter_conditions)


def apply_dynamic_filters(queryset, search_val_dict, order_by):
    if search_val_dict:
        queryset = dynamic_filter(queryset, search_val_dict)
        queryset = queryset.order_by(order_by)
    return queryset