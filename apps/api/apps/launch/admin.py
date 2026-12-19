from django.contrib import admin

from .models import Launch


@admin.register(Launch)
class LaunchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "project",
        "provider",
        "cluster",
        "symbol",
        "status",
        "pool_address",
        "created_at",
    )
    list_filter = ("provider", "cluster", "status")
    search_fields = ("name", "symbol", "base_mint", "pool_address")
    readonly_fields = (
        "id",
        "project",
        "created_by",
        "provider",
        "cluster",
        "status",
        "creator_wallet",
        "base_mint",
        "config_address",
        "pool_address",
        "unsigned_transaction",
        "blockhash",
        "last_valid_block_height",
        "required_signers",
        "signatures",
        "provider_payload",
        "error",
        "created_at",
        "updated_at",
    )
