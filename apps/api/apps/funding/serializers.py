from rest_framework import serializers

MIN_TRANCHE_LAMPORTS = 1


class TrancheInputSerializer(serializers.Serializer):
    milestone_id = serializers.UUIDField()
    amount_lamports = serializers.IntegerField(min_value=MIN_TRANCHE_LAMPORTS)


class CampaignCreateSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=2, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    goal_lamports = serializers.IntegerField(min_value=MIN_TRANCHE_LAMPORTS)
    deadline = serializers.DateTimeField()
    tranches = TrancheInputSerializer(many=True, allow_empty=False)
    launch_id = serializers.UUIDField(required=False, allow_null=True)


class ContributeSerializer(serializers.Serializer):
    amount_lamports = serializers.IntegerField(min_value=MIN_TRANCHE_LAMPORTS)

