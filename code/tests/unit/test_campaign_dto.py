from datetime import datetime, timezone

import pytest

from src.schemas.campaign_dto import CampaignDTO


def test_create_campaign_dto():
    dto = CampaignDTO.from_create(
        {
            "name": "  Imperial Crusade  ",
            "description": "  War for Kronus  ",
            "start_at": datetime(2026, 12, 1),
            "ends_at": datetime(2026, 12, 20),
        }
    )

    assert dto.name == "Imperial Crusade"
    assert dto.description == "War for Kronus"
    assert dto.start_at == datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_campaign_name_required():
    with pytest.raises(ValueError, match="required"):
        CampaignDTO.from_create(
            {
                "name": "   ",
            }
        )


def test_campaign_name_too_long():
    with pytest.raises(ValueError, match="150"):
        CampaignDTO.from_create(
            {
                "name": "A" * 151,
            }
        )


def test_campaign_invalid_dates():
    with pytest.raises(ValueError, match="end date"):
        CampaignDTO.from_create(
            {
                "name": "Imperial Crusade",
                "start_at": datetime(2026, 12, 20),
                "ends_at": datetime(2026, 12, 1),
            }
        )


def test_campaign_optional_fields():
    dto = CampaignDTO.from_create(
        {
            "name": "Imperial Crusade",
        }
    )

    assert dto.description is None
    assert dto.start_at is None
    assert dto.ends_at is None


def test_campaign_invalid_date_type():
    with pytest.raises(ValueError, match="start_at"):
        CampaignDTO.from_create(
            {
                "name": "Imperial Crusade",
                "start_at": 12345,
            }
        )
