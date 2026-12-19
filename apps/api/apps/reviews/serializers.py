from rest_framework import serializers


class ReviewerCreateSerializer(serializers.Serializer):
    wallet_address = serializers.CharField(min_length=32, max_length=44)
    is_automated = serializers.BooleanField(default=False)


class DisputeCreateSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=20, max_length=4000)


class DisputeResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["upheld", "rejected"])
    resolution = serializers.CharField(min_length=5, max_length=4000)


class ConflictDeclarationSerializer(serializers.Serializer):
    has_conflict = serializers.BooleanField()
    details = serializers.CharField(required=False, allow_blank=True, max_length=4000)

    def validate(self, attrs):
        if attrs["has_conflict"] and not (attrs.get("details") or "").strip():
            raise serializers.ValidationError(
                {"details": "Describe the conflict before declaring it."}
            )
        return attrs
