from rest_framework import serializers

from .models import AllocationSource
from .validation import ADDRESS_RE, PlanValidationError, validate_plan


class BucketSerializer(serializers.Serializer):
    bucket = serializers.ChoiceField(
        choices=[
            "team",
            "insider",
            "advisor",
            "treasury",
            "liquidity",
            "public_sale",
            "community",
            "ecosystem",
            "other",
        ]
    )
    label = serializers.CharField(max_length=80)
    wallet = serializers.CharField(
        required=False, allow_blank=True, max_length=44
    )
    token_account = serializers.CharField(
        required=False, allow_blank=True, max_length=44
    )
    amount = serializers.CharField(max_length=32)
    vesting = serializers.JSONField(required=False, allow_null=True)


class TokenomicsPlanRequest(serializers.Serializer):
    mint = serializers.RegexField(ADDRESS_RE, max_length=44)
    total_supply = serializers.CharField(max_length=32)
    source = serializers.ChoiceField(
        choices=AllocationSource.choices, default=AllocationSource.FOUNDER_DECLARED
    )
    evidence_url = serializers.URLField(
        required=False, allow_blank=True, max_length=2048
    )
    notes = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    buckets = BucketSerializer(many=True)

    def validate(self, attrs):
        try:
            supply, buckets = validate_plan(
                total_supply=attrs["total_supply"],
                buckets=[dict(bucket) for bucket in attrs["buckets"]],
            )
        except PlanValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        attrs["total_supply"] = supply
        attrs["buckets"] = buckets
        return attrs


class PlanDecisionRequest(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    note = serializers.CharField(required=False, allow_blank=True, max_length=280)
