"""Exceptions whose messages are safe to show to end users, plus the single place that decides what users see."""


class ConfigError(RuntimeError):
    """A required credential or setting is missing."""


class ProviderError(RuntimeError):
    """An upstream API failed. The message never contains URLs, ids or tokens."""


def user_facing_error(exc: BaseException) -> str:
    if isinstance(exc, (ConfigError, ProviderError)):
        return str(exc)
    return "Something went wrong while generating a reply. Please try again."
