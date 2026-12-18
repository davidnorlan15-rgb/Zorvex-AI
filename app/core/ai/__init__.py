"""
Zorvex AI - Core AI package.

Provides access to the AI model management components.
"""

from app.core.ai.model_manager import (
    OllamaError,
    OllamaModelManager,
)

__all__ = [
    "OllamaError",
    "OllamaModelManager",
]