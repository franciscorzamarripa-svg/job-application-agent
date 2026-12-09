"""Job application agent: read a posting, score the match, draft the cover letter."""

from .pipeline import ApplicationDraft, run

__all__ = ["ApplicationDraft", "run"]
__version__ = "0.1.0"
