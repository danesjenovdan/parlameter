from datetime import datetime

from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models import Count

from parlacards.utils import get_playing_fields
from parladata.models import (
    Law,
    LegislationConsideration,
    Mandate,
    Motion,
    Organization,
    Session,
    Speech,
    Vote,
)
from parladata.update_utils import send_email


def check_for_duplicated_sessions():
    """
    Test whether there are sessions of the same organization with the same name
    """
    timestamp = datetime.now()
    duplicated_sessions = (
        Session.objects.filter(mandate=2)
        .values("name", "organizations")
        .annotate(same_name=Count("name"))
        .filter(same_name__gt=1)
    )
    for session in duplicated_sessions:
        session["id"] = list(
            Session.objects.filter(
                mandate=2, name=session["name"], organizations=session["organizations"]
            ).values_list("id", flat=True)
        )
    return duplicated_sessions


def check_for_duplicated_votes():
    """
    Test whether there are vote with the same name and timestamp
    """
    timestamp = datetime.now()
    pfs = get_playing_fields(timestamp)
    duplicated_votes = (
        Vote.objects.filter(motion__session__organizations__in=pfs)
        .values("name", "timestamp")
        .annotate(same_name=Count("name"))
        .filter(same_name__gt=1)
    )
    return duplicated_votes


def check_num_of_ballots_per_vote():
    """
    Test whether there is a vote where there is no correct number of ballots in relation to the number of voters.
    """
    timestamp = datetime.now()
    pfs = get_playing_fields(timestamp)
    invalid_votes = []
    for pf in pfs:
        vv = Vote.objects.filter(motion__session__organizations=pf).distinct()
        for v in vv:
            number_of_voters = pf.number_of_voters_at(timestamp=v.timestamp)
            count = v.ballots.count()
            if count != number_of_voters:
                voters = pf.query_voters(v.timestamp)
                extra_voter_id = v.ballots.exclude(personvoter__in=voters).values_list(
                    "personvoter__id", flat=True
                )
                missing_voter_ids = set(voters.values_list("id", flat=True)) - set(
                    v.ballots.values_list("personvoter__id", flat=True)
                )
                invalid_votes.append(
                    {
                        "vote": v,
                        "count": count,
                        "number_of_voters": number_of_voters,
                        "extra_voter_id": list(extra_voter_id),
                        "missing_voter_ids": list(missing_voter_ids),
                        "date": v.timestamp.isoformat(),
                    }
                )
    return invalid_votes


def check_for_duplicated_speeches(session_ids=None):
    """
    Test whether there are duplicated speech.
    """
    madnate_id = Mandate.objects.last().id
    if session_ids:
        duplicated_speeches = (
            Speech.objects.filter_valid_speeches()
            .filter(session__mandate=madnate_id, session__id__in=session_ids)
            .values("content", "speaker", "session", "start_time", "order")
            .annotate(same_name=Count("content"))
            .filter(same_name__gt=1)
        )
    else:
        duplicated_speeches = (
            Speech.objects.filter_valid_speeches()
            .filter(session__mandate=madnate_id)
            .values("content", "speaker", "session", "start_time", "order")
            .annotate(same_name=Count("content"))
            .filter(same_name__gt=1)
        )
    return duplicated_speeches


def get_session_with_duplicated_speeches():
    duplicated_speeches = check_for_duplicated_speeches()
    session_ids = set([d["session"] for d in duplicated_speeches])
    return Session.objects.filter(id__in=session_ids)


def check_for_votes_without_motion():
    """
    Test whether there are votes without an attached motion.
    """
    return Vote.objects.filter(motion__isnull=True)


def check_for_motion_without_vote():
    """
    Test whether there are motions without an attached vote.
    """
    return Motion.objects.filter(vote__isnull=True)


def check_for_motions_without_session():
    """
    Test whether there are motions without an attached session.
    """
    return Motion.objects.filter(session__isnull=True)


def check_for_legislation_without_status_and_with_ended_procedure():
    """
    Test whether there are legislations without a status but with an ended procedure.
    """
    mandate = Mandate.objects.last()
    return Law.objects.filter(
        mandate=mandate,
        status__name="in_procedure",
        legislationconsideration__procedure_phase__name__in=[
            "sprejet predlog",
            "sprejet sklep",
            "konec postopka",
        ],
    )


def check_for_legislation_consideration_without_timestamp():
    """
    Test whether there are legislation considerations without a timestamp.
    """
    mandate = Mandate.objects.last()
    return LegislationConsideration.objects.filter(
        timestamp=None, timestamp_manual=None, legislation__mandate=mandate
    )


def check_pg_without_parser_names():
    """
    Test whether organizations with classification are missing parser names.
    """
    return Organization.objects.exclude(classification__isnull=True).exclude(
        classification=""
    ).filter(parser_names__isnull=True) | Organization.objects.exclude(
        classification__isnull=True
    ).exclude(
        classification=""
    ).filter(
        parser_names=""
    )


def run_tests():
    duplicated_sessions = check_for_duplicated_sessions()
    duplicated_votes = check_for_duplicated_votes()
    invalid_ballots = check_num_of_ballots_per_vote()
    sessions_with_duplicated_speeches = get_session_with_duplicated_speeches()
    votes_without_motion = check_for_votes_without_motion()
    motions_without_vote = check_for_motion_without_vote()
    motions_without_session = check_for_motions_without_session()
    pg_without_parser_names = check_pg_without_parser_names()
    legislation_without_status_and_with_ended_procedure = (
        check_for_legislation_without_status_and_with_ended_procedure()
    )
    legislation_consideration_without_timestamp = (
        check_for_legislation_consideration_without_timestamp()
    )

    parser_permission_group = Group.objects.filter(
        name__icontains="parser_owners"
    ).first()

    assert bool(parser_permission_group), "There's no parser owners permission group"

    if (
        duplicated_sessions
        or duplicated_votes
        or invalid_ballots
        or sessions_with_duplicated_speeches
        or votes_without_motion
        or motions_without_session
        or motions_without_vote
        or pg_without_parser_names
        or legislation_without_status_and_with_ended_procedure
        or legislation_consideration_without_timestamp
    ):
        for parser_owner in parser_permission_group.user_set.all():
            send_email(
                f"On parlameter {settings.BASE_URL} is some data corruption",
                parser_owner.email,
                "data_validation_email.html",
                {
                    "base_url": settings.BASE_URL,
                    "duplicated_sessions": duplicated_sessions,
                    "duplicated_votes": duplicated_votes,
                    "invalid_ballots": invalid_ballots,
                    "sessions_with_duplicated_speeches": sessions_with_duplicated_speeches,
                    "votes_without_motion": votes_without_motion,
                    "motions_without_session": motions_without_session,
                    "motions_without_vote": motions_without_vote,
                    "pg_without_parser_names": pg_without_parser_names,
                    "legislation_without_status_and_with_ended_procedure": legislation_without_status_and_with_ended_procedure,
                    "legislation_consideration_without_timestamp": legislation_consideration_without_timestamp,
                },
            )
