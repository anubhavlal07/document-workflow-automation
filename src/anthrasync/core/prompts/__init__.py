"""Prompt templating. Canonical per-workflow prompts live at
``workflows/<task>/prompt.md`` and are rendered here with Jinja2."""

from anthrasync.core.prompts.manager import PromptManager, prompts

__all__ = ["PromptManager", "prompts"]
