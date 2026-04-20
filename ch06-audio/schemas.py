"""Pydantic schemas for the podcast CLI.

Kept in its own module so other scripts can import the same shapes
without duplicating the definition.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class PodcastSummary(BaseModel):
    """A compact summary of a single podcast episode."""

    episode_title: str = Field(
        ...,
        description="A concise title for the episode, inferred from the audio.",
    )
    one_line_summary: str = Field(
        ...,
        description="A single sentence capturing what the episode is about.",
    )
    key_takeaways: List[str] = Field(
        default_factory=list,
        description="Three to six bullet points capturing the main ideas.",
    )
    guest_quote: Optional[str] = Field(
        default=None,
        description="A short memorable quote from a guest, if the episode had one.",
    )
