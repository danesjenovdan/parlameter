from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from parladata.models.summary import Summary


class SummaryLinksInline(admin.TabularInline):
    model = Summary.links.through
    verbose_name = "Link"
    verbose_name_plural = "Links"
    extra = 0
    autocomplete_fields = ("link",)
    fields = ("link", "link_change_link", "is_parsable")
    readonly_fields = ("link_change_link", "is_parsable")

    def link_change_link(self, obj):
        if obj.link_id:
            url = reverse("admin:parladata_link_change", args=[obj.link_id])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.link)
        return "-"

    def is_parsable(self, obj):
        if obj.link_id:
            return obj.link.is_parsable
        return False

    is_parsable.boolean = True
    link_change_link.short_description = "Open link"
    is_parsable.short_description = "Is parsable"


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "law",
        "approved_at",
        "created_at",
        "updated_at",
    )
    search_fields = ("text",)
    readonly_fields = ("created_at", "updated_at")
    exclude = ("links",)
    inlines = (SummaryLinksInline,)

    def title(self, obj):
        return obj.text[:100] if obj.text else None
