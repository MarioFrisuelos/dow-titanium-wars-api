from uuid import UUID

from src.models.campaign import Campaign
from src.repositories.campaign_repository import CampaignRepository


def test_add_campaign(db_client):
    """Verify that a campaign can be persisted."""

    with db_client.session() as session:
        repository = CampaignRepository(session)

        campaign = Campaign(
            name="Imperial Crusade",
            description="Conquest of Kronus",
        )

        repository.add(campaign)

        campaign_id = campaign.id

        assert campaign_id is not None
        assert isinstance(campaign.uuid, UUID)

    # Confirm persistence in a separate transaction
    with db_client.session() as session:
        repository = CampaignRepository(session)
        saved = repository.get_by_id(campaign_id)

        assert saved is not None
        assert saved.name == "Imperial Crusade"
        assert saved.description == "Conquest of Kronus"


def test_get_campaign_by_uuid(db_client):
    """Verify lookup using the campaign UUID."""

    with db_client.session() as session:
        repository = CampaignRepository(session)
        campaign = repository.add(Campaign(name="Battle for Kronus"))

        campaign_uuid = campaign.uuid

    with db_client.session() as session:
        repository = CampaignRepository(session)

        result = repository.get_by_uuid(campaign_uuid)

        assert result is not None
        assert result.name == "Battle for Kronus"


def test_list_campaigns(db_client):
    """Verify campaigns can be retrieved in ID order."""

    with db_client.session() as session:
        repository = CampaignRepository(session)

        repository.add(Campaign(name="Campaign A"))
        repository.add(Campaign(name="Campaign B"))

    with db_client.session() as session:
        repository = CampaignRepository(session)

        campaigns = repository.list_all()

        assert len(campaigns) == 2
        assert [c.name for c in campaigns] == [
            "Campaign A",
            "Campaign B",
        ]


def test_update_campaign(db_client):
    """Verify SQLAlchemy persists changes to managed objects."""

    with db_client.session() as session:
        repository = CampaignRepository(session)
        campaign = repository.add(Campaign(name="Old Campaign"))

        campaign_id = campaign.id

    with db_client.session() as session:
        repository = CampaignRepository(session)
        campaign = repository.get_by_id(campaign_id)

        assert campaign is not None

        campaign.name = "Updated Campaign"

    with db_client.session() as session:
        repository = CampaignRepository(session)
        updated = repository.get_by_id(campaign_id)

        assert updated is not None
        assert updated.name == "Updated Campaign"


def test_delete_campaign(db_client):
    """Verify campaign deletion."""

    with db_client.session() as session:
        repository = CampaignRepository(session)
        campaign = repository.add(Campaign(name="Campaign to Delete"))

        campaign_id = campaign.id

    with db_client.session() as session:
        repository = CampaignRepository(session)
        campaign = repository.get_by_id(campaign_id)

        assert campaign is not None

        repository.delete(campaign)

    with db_client.session() as session:
        repository = CampaignRepository(session)

        assert repository.get_by_id(campaign_id) is None
