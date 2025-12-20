from rest_framework import serializers



class MyBaseSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        representation = super().to_representation(instance)

        # Convert Boolean fields to "0" or "1"
        for key, value in representation.items():
            if isinstance(value, bool):
                representation[key] = "1" if value else "0"
            elif value is None:
                representation[key] = ""
            elif not isinstance(value, (list, dict)):  # Exclude lists from being converted to strings
                representation[key] = str(value)

        # Handle dynamic field name replacement
        field_replacements = self.context.get('field_replacements', {})
        # for new_field, fields in field_replacements.items():
        #     language_code = self.context.get('langId', '1')
        #     if language_code == '1':
        #         representation[new_field] = representation.pop(fields[0], '')
        #         representation.pop(fields[1], None)
        #     else:
        #         representation[new_field] = representation.pop(fields[1], '')
        #         representation.pop(fields[0], None)

                # Handle dynamic ordering of fields
        field_order = self.context.get('field_order', [])
        if field_order:
            ordered_representation = {key: representation[key] for key in field_order if key in representation}
            return ordered_representation

        return representation
