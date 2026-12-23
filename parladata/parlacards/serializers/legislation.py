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


# statuses after which no further phases of the procedure are expected
FINISHED_LEGISLATION_STATUSES = ("enacted", "adopted", "rejected", "retracted")


def _legislation_procedure_phases(legislation):
    """
    Phases of the legislation procedure in order, for the legislation trail.

    The order comes from the default phases of the procedure type
    (ProcedureTypeDefaultPhase.order); each phase is marked done when the
    legislation has a consideration in it. Considerations in phases that are
    not among the default phases are placed by date after the last done
    phase that came before them. A default phase without a consideration
    that comes before a done phase is left out (the legislation did not go
    through it), and so are all phases without a consideration once the
    legislation has a finished status.
    """

    def consideration_date(consideration):
        return consideration.timestamp or consideration.timestamp_manual

    def date_key(timestamp, empty=datetime.min):
        # timestamps are timezone aware, datetime.min and datetime.max are not
        return timestamp.replace(tzinfo=None) if timestamp else empty

    # the latest consideration in each phase
    considerations = {}
    for consideration in legislation.legislationconsideration_set.exclude(
        procedure_phase__isnull=True
    ).select_related("procedure_phase"):
        current = considerations.get(consideration.procedure_phase_id)
        if current is None or date_key(consideration_date(consideration)) >= date_key(
            consideration_date(current)
        ):
            considerations[consideration.procedure_phase_id] = consideration

    default_phases = (
        [
            default_phase.procedure_phase
            for default_phase in legislation.procedure_type.default_phases.order_by(
                "order"
            ).select_related("procedure_phase")
        ]
        if legislation.procedure_type
        else []
    )
    final_phase_id = default_phases[-1].id if default_phases else None

    def phase_item(phase):
        consideration = considerations.get(phase.id)
        return {
            "id": phase.id,
            "name": phase.name,
            "timestamp": consideration_date(consideration) if consideration else None,
            "done": consideration is not None,
            "final": phase.id == final_phase_id,
        }

    def sort_date(item):
        return date_key(item["timestamp"], datetime.max)

    phases = [phase_item(phase) for phase in default_phases]
    default_phase_ids = {phase.id for phase in default_phases}
    other_phases = sorted(
        (
            phase_item(consideration.procedure_phase)
            for phase_id, consideration in considerations.items()
            if phase_id not in default_phase_ids
        ),
        key=sort_date,
    )
    for other in other_phases:
        position = 0
        for index, item in enumerate(phases):
            if item["done"] and sort_date(item) <= sort_date(other):
                position = index + 1
        phases.insert(position, other)

    last_done = max((i for i, item in enumerate(phases) if item["done"]), default=-1)
    finished = (
        legislation.status is not None
        and legislation.status.name in FINISHED_LEGISLATION_STATUSES
    )
    return [
        item
        for index, item in enumerate(phases)
        if item["done"] or (index > last_done and not finished)
    ]


class LegislationListSerializer(LegislationSerializer):
    """Legislation in lists, with the procedure phases for the legislation trail."""

    procedure = serializers.SerializerMethodField()

    def calculate_cache_key(self, legislation):
        return f'LegislationListSerializer_{legislation.id}_{legislation.updated_at.strftime("%Y-%m-%dT%H:%M:%S")}'

    def get_procedure(self, obj):
        return {
            "procedure_type": (
                obj.procedure_type.name if obj.procedure_type else None
            ),
            "phases": _legislation_procedure_phases(obj),
        }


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
