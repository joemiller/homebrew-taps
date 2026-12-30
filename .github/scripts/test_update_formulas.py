import contextlib
import io
import os
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.request
from hashlib import sha256
from http.client import IncompleteRead
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import update_formulas
from update_formulas import GitHub, RedirectWithinGitHub, UpdateError, update

RELEASES = "https://github.com/joemiller/tool/releases/download/"
ARCHIVES = "https://github.com/joemiller/tool/archive/refs/tags/"

PREBUILT = """\
class Tool < Formula
  desc "Example 1.2.3"
  version "1.2.3"

  on_macos do
    url "{releases}v1.2.3/tool_darwin.tar.gz"
    sha256 "{darwin}"
  end

  on_linux do
    url "{releases}v1.2.3/tool_1.2.3_linux.tar.gz"
    sha256 "{linux}"
  end

  depends_on "vault"

  def caveats
    "Run this: tool enable"
  end
end
"""

SOURCE_ARCHIVE = """\
class Tool < Formula
  url "{archives}v1.2.3.tar.gz"
  sha256 "{archive}"
  license "MIT"

  depends_on "go" => :build

  resource "other" do
    url "https://github.com/someone/other/archive/refs/tags/v1.2.3.tar.gz"
    sha256 "{other}"
  end
end
"""


def digest(content):
    return sha256(content.encode()).hexdigest()


def prebuilt(version="1.2.3", darwin="old darwin", linux="old linux"):
    text = PREBUILT.format(releases=RELEASES, darwin=digest(darwin), linux=digest(linux))
    return (
        text.replace('version "1.2.3"', f'version "{version}"')
        .replace("v1.2.3/", f"v{version}/")
        .replace("tool_1.2.3_", f"tool_{version}_")
    )


def source_archive(version="1.2.3", archive="old archive"):
    text = SOURCE_ARCHIVE.format(
        archives=ARCHIVES, archive=digest(archive), other=digest("other")
    )
    return text.replace(f"{ARCHIVES}v1.2.3", f"{ARCHIVES}v{version}")


class FakeGitHub:
    """Serves one release. files maps a url to its content."""

    def __init__(self, tag, files=None, **release):
        self.files = files or {}
        assets = [
            {"name": url.rsplit("/", 1)[1], "size": len(body), "digest": "sha256:" + digest(body)}
            for url, body in self.files.items()
            if url.startswith(RELEASES)
        ]
        self.release = {
            "tag_name": tag,
            "draft": False,
            "prerelease": False,
            "assets": assets,
            **release,
        }

    def latest_release(self, repo):
        assert repo == "tool"
        return self.release

    def fingerprint(self, url):
        return len(self.files[url]), digest(self.files[url])

    def text(self, url):
        return self.files[url]


class SlowServer(BaseHTTPRequestHandler):
    """Sends the kinds of responses that http.client does not always reject."""

    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.close_connection = True
        self.send_response(200)
        if self.path == "/complete":
            self.reply("Content-Length", "10", b"0123456789")
        elif self.path == "/short":
            self.reply("Content-Length", "10", b"01234")
        elif self.path == "/chunked":
            self.reply("Transfer-Encoding", "chunked", b"a\r\n0123456789\r\n0\r\n\r\n")
        elif self.path == "/chunked-short":
            self.reply("Transfer-Encoding", "chunked", b"a\r\n0123456789\r\n")
        elif self.path == "/no-length":
            self.reply("Connection", "close", b"01234")
        elif self.path == "/large":
            size = update_formulas.MAX_CHECKSUMS_BYTES + 1
            self.reply("Content-Length", str(size), b"x" * size)
        elif self.path == "/slow":
            self.reply("Content-Length", "100", b"")
            with contextlib.suppress(OSError):
                for _ in range(100):
                    self.wfile.write(b"x")
                    time.sleep(0.05)

    def reply(self, header, value, body):
        self.send_header(header, value)
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(body)

    def log_message(self, *args):
        pass


def start_server(test):
    server = ThreadingHTTPServer(("127.0.0.1", 0), SlowServer)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}"


def prebuilt_files(version, checksums=None):
    files = {
        f"{RELEASES}v{version}/tool_darwin.tar.gz": "new darwin",
        f"{RELEASES}v{version}/tool_{version}_linux.tar.gz": "new linux",
    }
    if checksums is None:
        checksums = {url.rsplit("/", 1)[1]: digest(body) for url, body in files.items()}
    lines = [f"{value}  {name}\n" for name, value in checksums.items()]
    files[f"{RELEASES}v{version}/checksums.txt"] = "".join(lines)
    return files


class UpdateTest(unittest.TestCase):
    def test_prebuilt_assets_change_only_version_url_and_sha256(self):
        text, _ = update(prebuilt(), FakeGitHub("v1.10.0", prebuilt_files("1.10.0")))
        self.assertEqual(text, prebuilt("1.10.0", "new darwin", "new linux"))

    def test_source_archive_changes_only_its_own_url_and_sha256(self):
        github = FakeGitHub("v1.2.4", {f"{ARCHIVES}v1.2.4.tar.gz": "new archive"})
        text, _ = update(source_archive(), github)
        self.assertEqual(text, source_archive("1.2.4", "new archive"))

    def test_same_or_lower_version_is_not_applied(self):
        for tag in ("v1.2.3", "v1.2.2", "v0.10.0"):
            with self.subTest(tag):
                files = prebuilt_files(tag.removeprefix("v"))
                text, _ = update(prebuilt(), FakeGitHub(tag, files))
                self.assertEqual(text, prebuilt())

    def test_versions_compare_as_numbers(self):
        text, _ = update(prebuilt("1.9.0"), FakeGitHub("v1.10.0", prebuilt_files("1.10.0")))
        self.assertIn('version "1.10.0"', text)

    def test_checksum_mismatch_is_rejected(self):
        files = prebuilt_files("1.2.4")
        files[f"{RELEASES}v1.2.4/tool_darwin.tar.gz"] = "tampered"
        with self.assertRaisesRegex(UpdateError, "does not match"):
            update(prebuilt(), FakeGitHub("v1.2.4", files))

    def test_asset_absent_from_checksums_file_is_rejected(self):
        files = prebuilt_files("1.2.4", {"tool_darwin.tar.gz": digest("new darwin")})
        with self.assertRaisesRegex(UpdateError, "does not match"):
            update(prebuilt(), FakeGitHub("v1.2.4", files))

    def test_missing_asset_is_rejected(self):
        files = prebuilt_files("1.2.4")
        del files[f"{RELEASES}v1.2.4/tool_1.2.4_linux.tar.gz"]
        with self.assertRaisesRegex(UpdateError, "no asset tool_1.2.4_linux"):
            update(prebuilt(), FakeGitHub("v1.2.4", files))

    def test_download_that_differs_from_the_release_api_is_rejected(self):
        for field, value in (("size", 1), ("digest", "sha256:" + digest("other"))):
            files = prebuilt_files("1.2.4")
            del files[f"{RELEASES}v1.2.4/checksums.txt"]
            github = FakeGitHub("v1.2.4", files)
            github.release["assets"][0][field] = value
            with self.subTest(field), self.assertRaisesRegex(UpdateError, field):
                update(prebuilt(), github)

    def test_asset_without_a_digest_is_accepted(self):
        github = FakeGitHub("v1.2.4", prebuilt_files("1.2.4"))
        for asset in github.release["assets"]:
            asset["digest"] = None
        text, _ = update(prebuilt(), github)
        self.assertEqual(text, prebuilt("1.2.4", "new darwin", "new linux"))

    def test_malicious_tags_are_rejected(self):
        for tag in (
            'v9.9.9"; system("id"); "',
            "v9.9.9\n",
            "v9.9.9#{exec}",
            "v9.9.9/../../../evil/repo",
            "v9.9.9-rc1",
            "v09.9.9",
            "v٩.9.9",
            "9.9.9",
            "$(id)",
        ):
            with self.subTest(tag), self.assertRaisesRegex(UpdateError, "release tag"):
                update(prebuilt(), FakeGitHub(tag))

    def test_drafts_and_prereleases_are_rejected(self):
        for flag in ("draft", "prerelease"):
            github = FakeGitHub("v1.2.4", prebuilt_files("1.2.4"), **{flag: True})
            with self.subTest(flag), self.assertRaises(UpdateError):
                update(prebuilt(), github)

    def test_formula_with_a_foreign_source_is_skipped(self):
        text = source_archive().replace("joemiller/tool", "openssh/openssh-portable")
        self.assertEqual(update(text, github=None)[0], text)

    def test_formula_with_mixed_versions_is_rejected(self):
        text = prebuilt().replace("v1.2.3/tool_darwin", "v1.2.2/tool_darwin")
        with self.assertRaisesRegex(UpdateError, "different repos or versions"):
            update(text, github=None)


class RedirectTest(unittest.TestCase):
    def test_downloads_do_not_leave_github(self):
        request = urllib.request.Request(RELEASES + "v1.2.4/tool.tar.gz")
        for url in ("https://evil.example/x", "http://github.com/x"):
            with self.subTest(url), self.assertRaisesRegex(UpdateError, "redirect"):
                RedirectWithinGitHub().redirect_request(request, None, 302, "", {}, url)


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.server = start_server(self)

    def test_complete_downloads_are_hashed(self):
        for path in ("/complete", "/chunked"):
            with self.subTest(path):
                result = GitHub(None).fingerprint(self.server + path)
                self.assertEqual(result, (10, digest("0123456789")))

    def test_truncated_downloads_are_rejected(self):
        for path, error in (
            ("/short", UpdateError),
            ("/chunked-short", IncompleteRead),
            ("/no-length", UpdateError),
        ):
            with self.subTest(path), self.assertRaises(error):
                GitHub(None).fingerprint(self.server + path)

    def test_checksums_file_over_the_limit_is_rejected(self):
        with self.assertRaisesRegex(UpdateError, "larger than"):
            GitHub(None).text(self.server + "/large")


class MainTest(unittest.TestCase):
    def test_invalid_release_does_not_block_other_formulas(self):
        self.check_bad_repo(lambda: FakeGitHub("v1; id").release, "is not vMAJOR")

    def test_slow_download_does_not_block_other_formulas(self):
        url = start_server(self) + "/slow"
        with mock.patch.object(update_formulas, "RUN_SECONDS", 1.5):
            self.check_bad_repo(lambda: GitHub(None).fingerprint(url), "took longer")

    def check_bad_repo(self, bad_release, message):
        class TwoRepos(FakeGitHub):
            def __init__(self, token):
                super().__init__("v1.2.4", prebuilt_files("1.2.4"))

            def latest_release(self, repo):
                return bad_release() if repo == "bad" else self.release

        with tempfile.TemporaryDirectory() as tap, contextlib.chdir(tap):
            bad = prebuilt().replace("joemiller/tool/", "joemiller/bad/")
            Path("Formula").mkdir()
            Path("Formula/a-bad.rb").write_text(bad)
            for name in ("b-tool", "c-tool"):
                Path(f"Formula/{name}.rb").write_text(prebuilt())
            os.environ.update(
                GIT_CONFIG_GLOBAL="/dev/null",
                GIT_AUTHOR_NAME="t",
                GIT_AUTHOR_EMAIL="t@example.com",
                GIT_COMMITTER_NAME="t",
                GIT_COMMITTER_EMAIL="t@example.com",
            )
            subprocess.run(["git", "init", "--quiet"], check=True)
            subprocess.run(["git", "add", "."], check=True)
            subprocess.run(["git", "commit", "--quiet", "-m", "start"], check=True)

            output = io.StringIO()
            with (
                mock.patch.object(update_formulas, "GitHub", TwoRepos),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(update_formulas.main(), 1)

            self.assertRegex(output.getvalue(), f"::error file=Formula/a-bad.rb::.*{message}")
            self.assertEqual(Path("Formula/a-bad.rb").read_text(), bad)
            log = subprocess.check_output(["git", "log", "--format=%s"], text=True)
            self.assertEqual(
                log.splitlines(),
                ["c-tool: update to 1.2.4", "b-tool: update to 1.2.4", "start"],
            )


if __name__ == "__main__":
    unittest.main()
