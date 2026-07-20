"""Model Context Protocol server exposing Vensim generation and native handoff tools."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .generator import generate_model
from .native import doctor, generate_dss_command, open_in_vensim
from .parser import inspect_model, validate_model
from .renderer import render_svg


mcp = FastMCP(
    "Vensim MCP",
    instructions=(
        "Generate and inspect portable Vensim .mdl models. Static validation is not a replacement "
        "for Vensim's Model Check or Units Check. On macOS, PLE can be opened for authoritative "
        "interactive validation; unattended command files require Vensim DSS."
    ),
    json_response=True,
)


@mcp.tool()
def vensim_doctor() -> dict:
    """Detect local Vensim and report the exact native automation boundary."""
    return doctor()


@mcp.tool()
def generate_vensim_model(spec_json: str, output_path: str) -> dict:
    """Generate a styled, runnable .mdl file from a JSON model specification."""
    output = generate_model(spec_json, output_path)
    return {"model": str(output), "validation": validate_model(output)}


@mcp.tool()
def inspect_vensim_model(model_path: str) -> dict:
    """Read equations, sketch objects, arrows, and views from a text .mdl model."""
    return inspect_model(model_path)


@mcp.tool()
def validate_vensim_model(model_path: str) -> dict:
    """Run a conservative static audit before opening the model in Vensim."""
    return validate_model(model_path)


@mcp.tool()
def render_vensim_preview(model_path: str, output_path: str) -> dict:
    """Render an SVG preview from the model's actual Vensim sketch records."""
    output = render_svg(model_path, output_path)
    return {"preview": str(output), "source_model": model_path}


@mcp.tool()
def open_vensim_model(model_path: str) -> dict:
    """Open a .mdl in the locally installed Vensim application."""
    return open_in_vensim(model_path)


@mcp.tool()
def create_vensim_dss_script(
    model_path: str, output_path: str, run_name: str = "current"
) -> dict:
    """Create a Vensim DSS .cmd batch script; PLE does not support this official path."""
    output = generate_dss_command(model_path, output_path, run_name)
    return {
        "command_file": str(output),
        "license_boundary": "Run this only with Vensim DSS; PLE command-file batch mode is unsupported.",
    }


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
