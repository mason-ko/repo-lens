"""Secret-handling helpers and logging conventions (Phase 1-2).

Logging convention (docs/ARCHITECTURE.md section 10):

- Never log GitHub tokens, LLM API keys, or ``Authorization`` headers -
  not at any log level, and never as part of an exception message.
- When a secret must appear in a log line or diagnostic output, pass it
  through :func:`mask_secret` first so the full value is never written.
- Connectors raise typed errors whose messages omit secret values; the
  GitHub client additionally never interpolates the token into messages.
"""


def mask_secret(value: str) -> str:
    """Return a partially masked representation of ``value`` for diagnostics.

    Values longer than 12 characters keep their first and last four
    characters with the middle replaced by a fixed-width asterisk run; the
    fixed width avoids leaking the original length. Shorter non-empty values
    are fully masked, and an empty value stays empty. Display-only: never use
    the result for comparison or validation.
    """
    if not value:
        return ""
    if len(value) <= 12:
        return "***"
    return f"{value[:4]}********{value[-4:]}"
