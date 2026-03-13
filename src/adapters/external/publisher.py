import logging

from application.interfaces.ports import EventPort
from domain.events import DomainEvent

logger = logging.getLogger(__name__)


class LogEventPublisher(EventPort):
    """Simple publisher that logs domain events.
    Replace with KafkaEvents or RabbitMQ adapter when needed.
    """

    async def publish(self, event: DomainEvent) -> None:
        logger.info(
            "domain_event",
            extra={
                "event_type": type(event).__name__,
                "occurred_at": event.occurred_at.isoformat(),
                "payload": {
                    k: str(v) for k, v in vars(event).items() if k != "occurred_at"
                },
            },
        )
