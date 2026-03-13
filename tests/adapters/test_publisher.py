"""Unit tests — LogEventPublisher."""
import logging
import pytest

from adapters.external.publisher import LogEventPublisher
from domain.events import UserRegistered
from uuid import uuid4


@pytest.mark.asyncio
async def test_publish_logs_event(caplog):
    publisher = LogEventPublisher()
    event = UserRegistered(user_id=uuid4(), email="alice@example.com")

    with caplog.at_level(logging.INFO, logger="adapters.external.publisher"):
        await publisher.publish(event)

    assert any("domain_event" in r.message or r.levelno == logging.INFO for r in caplog.records)


@pytest.mark.asyncio
async def test_publish_does_not_raise(caplog):
    """publish() must never raise regardless of event type."""
    publisher = LogEventPublisher()
    event = UserRegistered(user_id=uuid4(), email="bob@example.com")

    await publisher.publish(event)  # must not raise
