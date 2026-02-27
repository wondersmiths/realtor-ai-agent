"""SMS Channel - Twilio-based SMS integration for the Real Estate AI Agent."""

import asyncio
import os
from typing import Any

from loguru import logger

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "BusinessBot"))

from nanobot.channels.base import BaseChannel
from nanobot.bus.events import OutboundMessage
from nanobot.bus.queue import MessageBus


class SMSChannel(BaseChannel):
    """SMS channel using Twilio API."""

    name = "sms"

    def __init__(self, config: Any, bus: MessageBus):
        super().__init__(config, bus)
        self._twilio_client = None
        self._polling_task: asyncio.Task | None = None

    def _get_client(self):
        """Lazy-initialize Twilio client."""
        if self._twilio_client is None:
            try:
                from twilio.rest import Client
                account_sid = getattr(self.config, "account_sid", "") or os.getenv("TWILIO_ACCOUNT_SID", "")
                auth_token = getattr(self.config, "auth_token", "") or os.getenv("TWILIO_AUTH_TOKEN", "")
                if not account_sid or not auth_token:
                    logger.warning("Twilio credentials not configured. SMS sending will be simulated.")
                    return None
                self._twilio_client = Client(account_sid, auth_token)
            except ImportError:
                logger.warning("twilio package not installed. SMS sending will be simulated.")
                return None
        return self._twilio_client

    async def start(self) -> None:
        """Start the SMS channel. Sets up webhook listener for incoming SMS."""
        self._running = True
        logger.info("SMS channel started")
        # In production, this would set up a webhook endpoint for incoming SMS
        # For MVP, we just mark the channel as running

    async def stop(self) -> None:
        """Stop the SMS channel."""
        self._running = False
        if self._polling_task:
            self._polling_task.cancel()
            try:
                await self._polling_task
            except asyncio.CancelledError:
                pass
        logger.info("SMS channel stopped")

    async def send(self, msg: OutboundMessage) -> None:
        """Send an SMS message via Twilio."""
        to_number = msg.chat_id
        body = msg.content

        if not to_number:
            logger.error("No phone number (chat_id) specified for SMS")
            return

        client = self._get_client()
        phone_number = getattr(self.config, "phone_number", "") or os.getenv("TWILIO_PHONE_NUMBER", "")

        if client and phone_number:
            try:
                message = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: client.messages.create(
                        body=body[:1600],  # Twilio max
                        from_=phone_number,
                        to=to_number,
                    ),
                )
                logger.info(f"SMS sent to {to_number}: SID={message.sid}")
            except Exception as e:
                logger.error(f"Failed to send SMS to {to_number}: {e}")
        else:
            # Simulation mode
            logger.info(f"[SMS SIMULATED] To: {to_number} | Body: {body[:100]}...")

    async def handle_incoming_webhook(self, from_number: str, body: str) -> None:
        """Handle incoming SMS from Twilio webhook."""
        await self._handle_message(
            sender_id=from_number,
            chat_id=from_number,
            content=body,
            metadata={"channel_type": "sms"},
        )
