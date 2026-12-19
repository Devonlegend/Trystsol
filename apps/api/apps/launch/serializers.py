import base64
import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from rest_framework import serializers

BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
SYMBOL_RE = re.compile(r"^[A-Z0-9]{1,16}$")


class LaunchCreateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=64)
    symbol = serializers.CharField(min_length=1, max_length=16)
    # Optional: when omitted, the API generates and hosts a metadata JSON URL.
    uri = serializers.CharField(
        required=False, allow_blank=True, max_length=2048
    )
    description = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    base_mint = serializers.CharField(required=False, allow_blank=True, max_length=44)
    config_address = serializers.CharField(required=False, allow_blank=True, max_length=44)

    def validate_symbol(self, value):
        if not SYMBOL_RE.match(value):
            raise serializers.ValidationError(
                "Symbol must be 1-16 uppercase letters or digits."
            )
        return value

    def validate_uri(self, value):
        if not value:
            return value
        try:
            URLValidator(schemes=["http", "https"])(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError("URI must be an http(s) URL.") from exc
        return value

    def validate_base_mint(self, value):
        if value and not BASE58_RE.match(value):
            raise serializers.ValidationError("Enter a valid base58 Solana mint address.")
        return value

    def validate_config_address(self, value):
        if value and not BASE58_RE.match(value):
            raise serializers.ValidationError("Enter a valid base58 config address.")
        return value


class LaunchSubmitSerializer(serializers.Serializer):
    signed_transactions = serializers.ListField(
        child=serializers.CharField(max_length=10000),
        min_length=1,
        max_length=3,
    )

    def validate_signed_transactions(self, value):
        for item in value:
            try:
                decoded = base64.b64decode(item, validate=True)
            except (ValueError, TypeError) as exc:
                raise serializers.ValidationError(
                    "Each signed transaction must be base64."
                ) from exc
            if not decoded:
                raise serializers.ValidationError("A signed transaction is empty.")
        return value
