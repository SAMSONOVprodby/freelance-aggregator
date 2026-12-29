class CollectionSkippedError(Exception):
    """Raised when a source is not ready for collection."""


class StaleSourceRunError(TimeoutError):
    """Raised when a source run exceeds its recovery threshold."""
