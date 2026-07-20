"""Command-line entry point for generation, QA, preview, and native handoff."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .generator import generate_model
from .native import doctor, generate_dss_command, open_in_vensim
from .parser import inspect_model, validate_model
from .renderer import render_svg


def _dump(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vensim-mcp",
        description="Generate and validate presentation-ready Vensim .mdl models.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="detect local Vensim and automation capabilities")

    generate = commands.add_parser("generate", help="generate .mdl from a JSON specification")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--output", "-o", type=Path, required=True)

    validate = commands.add_parser("validate", help="audit a text .mdl model")
    validate.add_argument("model", type=Path)

    inspect = commands.add_parser("inspect", help="dump equations and sketch records")
    inspect.add_argument("model", type=Path)

    render = commands.add_parser("render", help="render an SVG preview")
    render.add_argument("model", type=Path)
    render.add_argument("--output", "-o", type=Path, required=True)

    open_command = commands.add_parser("open", help="open a model in local Vensim")
    open_command.add_argument("model", type=Path)

    dss = commands.add_parser("dss-script", help="create a DSS-only .cmd batch script")
    dss.add_argument("model", type=Path)
    dss.add_argument("--output", "-o", type=Path, required=True)
    dss.add_argument("--run-name", default="current")

    commands.add_parser("serve", help="run the MCP server over stdio")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        _dump(doctor())
        return 0
    if args.command == "generate":
        output = generate_model(args.spec, args.output)
        _dump({"model": str(output), "validation": validate_model(output)})
        return 0
    if args.command == "validate":
        result = validate_model(args.model)
        _dump(result)
        return 0 if result["ok"] else 1
    if args.command == "inspect":
        _dump(inspect_model(args.model))
        return 0
    if args.command == "render":
        output = render_svg(args.model, args.output)
        _dump({"preview": str(output)})
        return 0
    if args.command == "open":
        _dump(open_in_vensim(args.model))
        return 0
    if args.command == "dss-script":
        output = generate_dss_command(args.model, args.output, args.run_name)
        _dump({"command_file": str(output), "requires": "Vensim DSS"})
        return 0
    if args.command == "serve":
        from .server import main as serve

        serve()
        return 0
    raise AssertionError(f"unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
