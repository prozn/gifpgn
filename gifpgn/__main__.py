"""Render a PGN game from the command line."""

import argparse
import sys
from contextlib import nullcontext
from typing import TextIO

import chess.pgn

from . import CreateGifFromPGN, __version__


class _StrictGameBuilder(chess.pgn.GameBuilder):
    def handle_error(self, error: Exception) -> None:
        # Don't silently render the moves up to the first illegal one.
        raise ValueError(str(error)) from error


def _read_game(stream: TextIO, number: int) -> chess.pgn.Game:
    for _ in range(number - 1):
        if not chess.pgn.skip_game(stream):
            break
    else:
        game = chess.pgn.read_game(stream, Visitor=_StrictGameBuilder)
        if game is not None:
            return game
    raise ValueError(f"game {number} not found")


def _render(args: argparse.Namespace) -> None:
    with nullcontext(sys.stdin) if args.input == "-" else open(args.input, encoding="utf-8-sig") as stream:
        gif = CreateGifFromPGN(_read_game(stream, args.game))

    if args.size is not None:
        gif.board_size = args.size
    if args.duration is not None:
        gif.frame_duration = args.duration
    if args.flip:
        gif.reverse_board()
    if args.arrows:
        gif.enable_arrows()
    if args.headers:
        gif.add_headers()

    data = gif.generate()
    assert data is not None
    with nullcontext(sys.stdout.buffer) if args.output == "-" else open(args.output, "xb") as output:
        output.write(data.getbuffer())


def main() -> None:
    parser = argparse.ArgumentParser(prog="gifpgn", description="Render a chess game as an animated GIF.")
    parser.add_argument("input", help="UTF-8 PGN file, or - for stdin")
    parser.add_argument("output", help="new GIF file, or - for stdout")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--game", type=int, default=1, help="game number in the PGN (default: 1)")
    parser.add_argument("--size", type=int, help="board size in pixels, rounded down to a multiple of 8")
    parser.add_argument("--duration", type=float, help="seconds per frame (0.01 to 30)")
    parser.add_argument("--flip", action="store_true", help="show Black at the bottom")
    parser.add_argument("--arrows", action="store_true", help="show move and check arrows")
    parser.add_argument("--headers", action="store_true", help="show player names, captures and clocks")
    args = parser.parse_args()

    if args.game < 1:
        parser.error("--game must be at least 1")
    if args.size is not None and args.size < 8:
        parser.error("--size must be at least 8 pixels")
    # The renderer holds the final frame for 21 ticks; GIF delays use 16-bit centiseconds.
    if args.duration is not None and not 0.01 <= args.duration <= 30:
        parser.error("--duration must be between 0.01 and 30 seconds")

    try:
        _render(args)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
