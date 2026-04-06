from rest_framework import serializers


class MyBaseSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        representation = super().to_representation(instance)

        for key, value in representation.items():
            if isinstance(value, bool):
                representation[key] = "1" if value else "0"
            elif value is None:
                representation[key] = ""
            elif not isinstance(value, (list, dict)):
                representation[key] = str(value)

        field_replacements = self.context.get('field_replacements', {})
        field_order = self.context.get('field_order', [])
        if field_order:
            ordered_representation = {key: representation[key] for key in field_order if key in representation}
            return ordered_representation

        return representation
