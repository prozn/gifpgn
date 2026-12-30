import subprocess
import sys
from io import BytesIO

import pytest
from PIL import Image

from gifpgn import __version__


def run_cli(*args, stdin=b""):
    return subprocess.run([sys.executable, "-m", "gifpgn", *args], input=stdin, capture_output=True, check=False)


def test_version():
    result = run_cli("--version")
    assert result.returncode == 0
    assert __version__ in result.stdout.decode()


def test_render_selected_game(tmp_path):
    source = tmp_path / "games.pgn"
    target = tmp_path / "game.gif"
    source.write_text('[Event "One"]\n\n1. d4 *\n\n[Event "Two"]\n\n1. e4 e5 *\n', encoding="utf-8-sig")

    result = run_cli(source, target, "--game", "2", "--size", "163", "--duration", "0.25", "--headers")

    assert result.returncode == 0, result.stderr
    assert not result.stdout
    with Image.open(target) as image:
        assert image.format == "GIF"
        assert image.size == (160, 200)
        assert image.n_frames == 3
        assert image.info["duration"] == 250


def test_render_to_stdout():
    result = run_cli("-", "-", "--flip", "--arrows", stdin=b"1. c4 *")

    assert result.returncode == 0, result.stderr
    with Image.open(BytesIO(result.stdout)) as image:
        assert image.size == (480, 480)
        assert image.n_frames == 2
        assert image.info["duration"] == 500


@pytest.mark.parametrize(
    "pgn, args, message",
    [
        (b"", [], b"game 1"),
        (b"1. d4 *", ["--game", "2"], b"game 2"),
        (b"1. e4 e5 2. e4 *", [], b"illegal"),
        (b"*", [], b"moves"),
        (b"1. d4 *", ["--game", "0"], b"--game"),
        (b"1. d4 *", ["--size", "7"], b"--size"),
        (b"1. d4 *", ["--duration", "nan"], b"--duration"),
        (b"1. d4 *", ["--duration", "0"], b"--duration"),
    ],
)
def test_invalid_input_does_not_create_output(tmp_path, pgn, args, message):
    output = tmp_path / "output.gif"
    result = run_cli("-", output, *args, stdin=pgn)
    assert result.returncode == 2
    assert message in result.stderr.lower()
    assert b"Traceback" not in result.stderr
    assert not output.exists()


def test_does_not_overwrite_input(tmp_path):
    source = tmp_path / "game.pgn"
    source.write_bytes(b"1. c4 *")
    result = run_cli(source, source)
    assert result.returncode == 2
    assert b"game.pgn" in result.stderr
    assert source.read_bytes() == b"1. c4 *"
