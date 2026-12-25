from rest_framework import serializers

from .models import BASE58_ADDRESS_RE, WalletRole


class PreflightRequestSerializer(serializers.Serializer):
    chain = serializers.ChoiceField(choices=["devnet", "mainnet"], default="devnet")
    mint = serializers.RegexField(
        BASE58_ADDRESS_RE, required=False, max_length=44
    )
    wallet = serializers.RegexField(
        BASE58_ADDRESS_RE, required=False, max_length=44
    )
    address = serializers.RegexField(
        BASE58_ADDRESS_RE, required=False, max_length=44
    )
    transaction = serializers.CharField(
        required=False, max_length=4096, trim_whitespace=True
    )
    project = serializers.SlugField(required=False, max_length=140)

    def validate(self, attrs):
        if not any(
            attrs.get(field)
            for field in ("mint", "wallet", "address", "transaction", "project")
        ):
            raise serializers.ValidationError(
                "Provide a mint, a wallet, a transaction or a project."
            )
        return attrs


class WalletLabelProposalRequest(serializers.Serializer):
    wallet = serializers.RegexField(
        BASE58_ADDRESS_RE, max_length=44
    )
    role = serializers.ChoiceField(choices=WalletRole.choices)
    evidence_url = serializers.URLField(
        required=False, allow_blank=True, max_length=2048
    )
    note = serializers.CharField(required=False, allow_blank=True, max_length=280)


class ProposalDecisionRequest(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    note = serializers.CharField(required=False, allow_blank=True, max_length=280)
