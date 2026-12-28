from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceType,
)
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.permissions import (
    can_collect,
    get_collectable_sources,
)


@pytest.mark.parametrize(
    ("enabled", "status", "details", "expected"),
    [
        (
            True,
            SourcePermissionStatus.APPROVED,
            {"collection_allowed": True},
            True,
        ),
        (
            False,
            SourcePermissionStatus.APPROVED,
            {"collection_allowed": True},
            False,
        ),
        (
            True,
            SourcePermissionStatus.PENDING,
            {"collection_allowed": True},
            False,
        ),
        (
            True,
            SourcePermissionStatus.REJECTED,
            {"collection_allowed": True},
            False,
        ),
        (
            True,
            SourcePermissionStatus.APPROVED,
            {"collection_allowed": False},
            False,
        ),
        (
            True,
            SourcePermissionStatus.APPROVED,
            {},
            False,
        ),
        (
            True,
            SourcePermissionStatus.APPROVED,
            {"collection_allowed": "true"},
            False,
        ),
    ],
)
def test_can_collect(
    enabled: bool,
    status: SourcePermissionStatus,
    details: dict[str, object],
    expected: bool,
) -> None:
    source = Source(
        is_enabled=enabled,
        permission_status=status,
        permission_details=details,
    )

    assert can_collect(source) is expected


def test_get_collectable_sources() -> None:
    allowed_source = Source(
        name="Allowed Source",
        type=SourceType.SYNTHETIC,
        is_enabled=True,
        permission_status=SourcePermissionStatus.APPROVED,
        permission_details={"collection_allowed": True},
    )

    forbidden_source = Source(
        name="Forbidden Source",
        type=SourceType.SYNTHETIC,
        is_enabled=True,
        permission_status=SourcePermissionStatus.APPROVED,
        permission_details={"collection_allowed": False},
    )

    session = Mock(spec=Session)
    session.scalars.return_value.all.return_value = [
        allowed_source,
        forbidden_source,
    ]

    result = get_collectable_sources(session)

    assert result == [allowed_source]
    session.scalars.assert_called_once()
