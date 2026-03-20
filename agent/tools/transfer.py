import json
import logging

logger = logging.getLogger(__name__)


async def do_transfer_to_human(
    reason: str, conversation_summary: str, data_collected: dict
) -> dict:
    """Log transfer request. Actual SIP transfer is handled at the agent level."""
    logger.info(
        "Transfer requested: reason=%s, summary=%s, data=%s",
        reason,
        conversation_summary,
        json.dumps(data_collected),
    )
    return {"transfer_initiated": True}
