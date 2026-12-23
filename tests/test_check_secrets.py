import io
import zipfile

from check_secrets import main, scan_bytes

# Built at runtime so this file does not trip the check itself.
FAKE_TOKEN = b"123456789" + b":" + b"A" * 35


def _zip(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_finds_token_in_plain_file():
    assert scan_bytes("a.txt", b"TOKEN=" + FAKE_TOKEN) == [("a.txt", "Telegram bot token")]


def test_finds_token_and_env_file_inside_nested_zip():
    data = _zip({"inner.zip": _zip({".env": b"TOKEN=" + FAKE_TOKEN})})
    kinds = {kind for _name, kind in scan_bytes("a.zip", data)}
    assert kinds == {"Telegram bot token", ".env file"}


def test_example_env_is_allowed():
    assert scan_bytes(".env.example", b"TELEGRAM_BOT_TOKEN=your_token_here") == []


def test_repository_is_clean():
    assert main() == 0
