import contextlib
import io
import os
import subprocess
import tempfile
import unittest
import urllib.request
from hashlib import sha256
from pathlib import Path

import update_formulas
from update_formulas import RedirectWithinGitHub, UpdateError, update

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
        names = [u.rsplit("/", 1)[1] for u in self.files if u.startswith(RELEASES)]
        self.release = {
            "tag_name": tag,
            "draft": False,
            "prerelease": False,
            "assets": [{"name": name} for name in names],
            **release,
        }

    def latest_release(self, repo):
        assert repo == "tool"
        return self.release

    def sha256(self, url):
        return digest(self.files[url])

    def text(self, url):
        return self.files[url]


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


class MainTest(unittest.TestCase):
    def test_failure_is_reported_and_other_formulas_are_still_committed(self):
        class TwoRepos:
            def __init__(self, token):
                self.good = FakeGitHub("v1.2.4", prebuilt_files("1.2.4"))

            def latest_release(self, repo):
                return FakeGitHub("v1; id").release if repo == "bad" else self.good.release

            def sha256(self, url):
                return self.good.sha256(url)

            def text(self, url):
                return self.good.text(url)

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

            original, update_formulas.GitHub = update_formulas.GitHub, TwoRepos
            self.addCleanup(setattr, update_formulas, "GitHub", original)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(update_formulas.main(), 1)

            self.assertIn("::error file=Formula/a-bad.rb::", output.getvalue())
            self.assertEqual(Path("Formula/a-bad.rb").read_text(), bad)
            log = subprocess.check_output(["git", "log", "--format=%s"], text=True)
            self.assertEqual(
                log.splitlines(),
                ["c-tool: update to 1.2.4", "b-tool: update to 1.2.4", "start"],
            )


if __name__ == "__main__":
    unittest.main()
