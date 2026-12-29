"""Provider-neutral, reference-only crew handoffs."""

from .packet import (
    build_handoff_packet,
    locked_handoff_fields,
    verify_handoff_packet,
    write_handoff_packet,
)
from .mcp_verify import verify_mcp_config

__all__ = [
    "build_handoff_packet",
    "locked_handoff_fields",
    "verify_handoff_packet",
    "write_handoff_packet",
    "verify_mcp_config",
]
