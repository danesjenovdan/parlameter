from datetime import datetime

from django.db.models import Q
from rest_framework import serializers
from rest_framework.exceptions import NotFound

from parlacards.serializers.common import CommonCachableSerializer, CommonSerializer
from parlacards.serializers.link import LinkSerializer
from parlacards.serializers.vote import BareVoteSerializer
from parladata.models.link import Link
from parladata.models.summary import Summary
from parladata.models.vote import Vote


def _serialize_legislation_documents(legislation, context=None):
    links = (
        Link.objects.filter(
            Q(motion__law=legislation)
            | Q(legislation_consideration__legislation=legislation)
            | Q(legislation=legislation)
        )
        .exclude(tags__name="vote-pdf")
        .select_related("legislation_consideration__procedure_phase")
        .distinct("url")
    )

    documents = []
    for link in links:
        doc = LinkSerializer(link, context=context).data
        phase = None
        if link.legislation_consideration:
            phase = link.legislation_consideration.procedure_phase
        doc["group"] = phase.name if phase and phase.name else "law"
        documents.append(doc)
    return documents


class LegislationSerializer(CommonCachableSerializer):
    id = serializers.IntegerField()
    uid = serializers.CharField()
    text = serializers.CharField()
    epa = serializers.CharField()
    status = serializers.SerializerMethodField()
    passed = serializers.BooleanField()
    classification = serializers.SerializerMethodField()
    has_votes = serializers.BooleanField()
    has_abstract = serializers.BooleanField()
    timestamp = serializers.DateTimeField()
    last_consideration = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_status(self, obj):
        return obj.status.name if obj.status else None

    def get_classification(self, obj):
        return obj.classification.name if obj.classification else None

    def get_last_consideration(self, obj):
        last_consideration = (
            obj.legislationconsideration_set.exclude(timestamp__isnull=True)
            .order_by("-timestamp")
            .first()
        )
        return last_consideration.timestamp if last_consideration else None


class LegislationDetailSerializer(LegislationSerializer):
    votes = serializers.SerializerMethodField()
    abstract = serializers.CharField()
    documents = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationDetailSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_votes(self, obj):
        votes = Vote.objects.filter(motion__law=obj)
        return BareVoteSerializer(votes, many=True, context=self.context).data

    def get_documents(self, obj):
        return _serialize_legislation_documents(obj, context=self.context)


class LegislationBasicInfoDetailSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    text = serializers.CharField()
    epa = serializers.CharField()
    status = serializers.CharField(source="status.name")


class LegislationInfoSerializer(CommonCachableSerializer):
    epa = serializers.CharField()
    proposed_by = serializers.CharField(source="proposer_text")
    classification = serializers.SerializerMethodField()
    procedure_type = serializers.SerializerMethodField()
    timestamp = serializers.DateTimeField()
    tags = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationInfoSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_classification(self, obj):
        return obj.classification.name if obj.classification else None

    def get_procedure_type(self, obj):
        return obj.procedure_type.name if obj.procedure_type else None

    def get_tags(self, obj):
        return [tag.name for tag in obj.tags.all()]


class LegislationProcedureSerializer(CommonCachableSerializer):
    procedure_type = serializers.SerializerMethodField()
    considerations = serializers.SerializerMethodField()
    future_considerations = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationProcedureSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_procedure_type(self, obj):
        return obj.procedure_type.name if obj.procedure_type else None

    def get_considerations(self, obj):
        considerations = (
            obj.legislationconsideration_set.all()
            .prefetch_related("procedure_phase")
            .distinct("procedure_phase", "timestamp")
            .order_by("timestamp")
        )
        return sorted(
            [
                {
                    "id": consideration.id,
                    "name": consideration.procedure_phase.name,
                    "timestamp": (
                        consideration.timestamp
                        if consideration.timestamp
                        else consideration.timestamp_manual
                    ),
                }
                for consideration in considerations
            ],
            key=lambda x: x["timestamp"] if x["timestamp"] else datetime.max,
        )

    def get_future_considerations(self, obj):
        last_consideration = (
            obj.legislationconsideration_set.all()
            .prefetch_related("procedure_phase")
            .distinct("procedure_phase", "timestamp")
            .order_by("timestamp")
            .last()
        )
        last_consideration_phase_name = (
            last_consideration.procedure_phase.name
            if last_consideration and last_consideration.procedure_phase
            else None
        )
        # Show only the phases that come after the last consideration
        future_phases = []
        last_phase_found = False
        procedure_type_default_phases = (
            (
                obj.procedure_type.default_phases.all()
                .order_by("order")
                .prefetch_related("procedure_phase")
            )
            if obj.procedure_type
            else []
        )
        for phase in procedure_type_default_phases:
            if last_phase_found or last_consideration_phase_name is None:
                future_phases.append(
                    {
                        "id": phase.procedure_phase.id,
                        "name": phase.procedure_phase.name,
                    }
                )
            if phase.procedure_phase.name == last_consideration_phase_name:
                last_phase_found = True
        return future_phases


class LegislationListSerializer(LegislationSerializer):
    """Legislation in lists, with the procedure for the legislation trail."""

    procedure = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationListSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_procedure(self, obj):
        return LegislationProcedureSerializer(obj, context=self.context).data


class LegislationSummarySerializer(CommonCachableSerializer):
    summary = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField()

    def get_approved_summary(self, obj):
        law_summary = Summary.objects.filter(law=obj)
        approved_summary = law_summary.filter(approved_at__isnull=False)
        if approved_summary.exists():
            return approved_summary.latest("approved_at")
        elif law_summary.exists():
            if law_summary.latest("created_at").error == Summary.Error.PARSING_FAILED:
                return law_summary.latest("created_at")
        return None

    def calculate_cache_key(self, legislation):
        summary = self.get_approved_summary(legislation)
        if summary:
            return f'LegislationSummarySerializer_{legislation.id}_{summary.id}_{summary.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'
        else:
            summary = None
            return f'LegislationSummarySerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_summary(self, obj):
        summary = self.get_approved_summary(obj)

        if summary:
            data = {
                "text": summary.text,
                "links": (
                    LinkSerializer(summary.links, context=self.context, many=True).data
                    if summary.links.exists()
                    else None
                ),
                "ai_model": summary.ai_model,
                "ai_model_version": summary.ai_model_version,
                "updated_at": summary.created_at,
            }
            if summary.error:
                data["error"] = "E67"  # summary.error
            return data
        else:
            links = Link.objects.filter(
                Q(legislation=obj) | Q(legislation_consideration__legislation=obj),
                Q(tags__name__icontains="proposal")
                | Q(tags__name__icontains="enacted"),
            )
            return {
                "text": None,
                "links": LinkSerializer(links, context=self.context, many=True).data,
                "ai_model": None,
                "ai_model_version": None,
                "error": "No approved summary found for this legislation.",
            }
        raise NotFound("No approved summary found for this legislation.")
