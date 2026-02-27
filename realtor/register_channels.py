"""Register custom channels with the nanobot channel manager."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "BusinessBot"))

from realtor.channels.sms import SMSChannel


def register_realtor_channels(channel_manager, config, bus) -> None:
    """Register custom channels (SMS) with the channel manager."""
    sms_config = getattr(config.channels, "sms", None)
    if sms_config and getattr(sms_config, "enabled", False):
        sms_channel = SMSChannel(sms_config, bus)
        channel_manager.register(sms_channel)
        print("  Registered channel: sms")
    else:
        print("  SMS channel not enabled in config (skipped)")
