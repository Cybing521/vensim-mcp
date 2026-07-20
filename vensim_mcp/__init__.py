"""Vensim MCP package."""

from .generator import generate_model
from .native import detect_vensim, open_in_vensim
from .parser import inspect_model, validate_model
from .renderer import render_svg

__all__ = [
    "detect_vensim",
    "generate_model",
    "inspect_model",
    "open_in_vensim",
    "render_svg",
    "validate_model",
]

__version__ = "0.1.0"
