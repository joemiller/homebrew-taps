#!/usr/bin/env python3
"""Update the formulas in this tap to the latest release of their source repo.

Everything that comes from a release (tag, asset names, file contents) is
untrusted. It is validated, compared or hashed. It is never executed.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

OWNER_URL = "https://github.com/joemiller/"
API_URL = "https://api.github.com/repos/joemiller/"
DOWNLOAD_HOSTS = {
    "github.com",
    "codeload.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
}

NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"
FILENAME = r"[A-Za-z0-9._-]+"

URL_LINE = re.compile(r"""^\s*url\s+["']([^"']*)["']""")
SHA256_LINE = re.compile(r"""^\s*sha256\s+["']([0-9a-f]{64})["']""")
VERSION_LINE = re.compile(r"""^\s*version\s+["']([^"']*)["']""")
SOURCE_PATH = re.compile(
    rf"(?P<repo>{FILENAME})/(?:"
    rf"releases/download/v(?P<release>{VERSION})/(?P<asset>{FILENAME})"
    rf"|archive/(?:refs/tags/)?v(?P<archive>{VERSION})\.tar\.gz)"
)
CHECKSUM_LINE = re.compile(rf"([0-9a-f]{{64}}) [ *]({FILENAME})")


class UpdateError(Exception):
    pass


@dataclass(frozen=True)
class Source:
    url_line: int
    sha256_line: int
    url: str
    sha256: str
    repo: str
    version: str
    asset: str | None


class GitHub:
    def __init__(self, token):
        self.token = token
        self.api = urllib.request.build_opener(RefuseRedirect)
        self.web = urllib.request.build_opener(RedirectWithinGitHub)

    def latest_release(self, repo):
        request = urllib.request.Request(API_URL + repo + "/releases/latest")
        request.add_header("Accept", "application/vnd.github+json")
        if self.token:
            request.add_header("Authorization", "Bearer " + self.token)
        try:
            with self.api.open(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            raise

    def sha256(self, url):
        with self.web.open(url, timeout=60) as response:
            return hashlib.file_digest(response, "sha256").hexdigest()

    def text(self, url):
        with self.web.open(url, timeout=60) as response:
            return response.read(1024 * 1024).decode()


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    # urllib forwards the Authorization header to the redirect target.
    def redirect_request(self, *args):
        return None


class RedirectWithinGitHub(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc not in DOWNLOAD_HOSTS:
            raise UpdateError(f"refusing redirect to {target.netloc!r}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def main():
    github = GitHub(os.environ.get("GITHUB_TOKEN"))
    failed = False
    for path in sorted(Path("Formula").glob("*.rb")):
        try:
            update_file(path, github)
        except Exception as error:  # one bad release must not block the others
            failed = True
            print(f"::error file={path}::{path.stem}: {error!r}")
    return 1 if failed else 0


def update_file(path, github):
    old_text = path.read_text(encoding="utf-8")
    new_text, message = update(old_text, github)
    print(f"{path.stem}: {message}")
    if new_text == old_text:
        return
    path.write_text(new_text, encoding="utf-8")
    subject = f"{path.stem}: {message}"
    subprocess.run(["git", "commit", "--quiet", "-m", subject, "--", str(path)], check=True)


def update(text, github):
    """Return the new formula text and a short description of the result."""
    lines = text.splitlines(keepends=True)
    sources = find_sources(lines)
    if not sources:
        return text, "skipped, no joemiller release source"
    repo, current = single_origin(sources)
    version_lines = [i for i, line in enumerate(lines) if VERSION_LINE.match(line)]
    if any(VERSION_LINE.match(lines[i])[1] != current for i in version_lines):
        raise UpdateError("the version line and the url versions differ")

    release = github.latest_release(repo)
    if release is None:
        return text, "skipped, the source repo has no release"
    latest = release_version(release)
    if version_key(latest) <= version_key(current):
        return text, f"unchanged at {current}, latest release is {latest}"

    assets = {asset["name"] for asset in release["assets"]}
    checksums = release_checksums(repo, latest, assets, github)
    for i in version_lines:
        lines[i] = lines[i].replace(current, latest)
    for source in sources:
        url, sha256 = resolve(source, latest, assets, checksums, github)
        lines[source.url_line] = lines[source.url_line].replace(source.url, url)
        lines[source.sha256_line] = lines[source.sha256_line].replace(source.sha256, sha256)
    return "".join(lines), f"update to {latest}"


def find_sources(lines):
    sources = []
    for i, line in enumerate(lines):
        url_match = URL_LINE.match(line)
        if not url_match or not url_match[1].startswith(OWNER_URL):
            continue
        url = url_match[1]
        path = SOURCE_PATH.fullmatch(url.removeprefix(OWNER_URL))
        if not path:
            raise UpdateError(f"unsupported url {url!r}")
        sha256_line = find_sha256(lines, i)
        sources.append(
            Source(
                url_line=i,
                sha256_line=sha256_line,
                url=url,
                sha256=SHA256_LINE.match(lines[sha256_line])[1],
                repo=path["repo"],
                version=path["release"] or path["archive"],
                asset=path["asset"],
            )
        )
    return sources


def find_sha256(lines, url_line):
    for i in range(url_line + 1, len(lines)):
        if URL_LINE.match(lines[i]):
            break
        if SHA256_LINE.match(lines[i]):
            return i
    raise UpdateError(f"no sha256 after the url on line {url_line + 1}")


def single_origin(sources):
    origins = {(source.repo, source.version) for source in sources}
    if len(origins) != 1:
        raise UpdateError(f"urls use different repos or versions: {sorted(origins)}")
    return origins.pop()


def release_version(release):
    if release["draft"] or release["prerelease"]:
        raise UpdateError("the latest release is a draft or a prerelease")
    tag = release["tag_name"]
    if not re.fullmatch("v" + VERSION, tag):
        raise UpdateError(f"release tag {tag!r} is not vMAJOR.MINOR.PATCH")
    return tag.removeprefix("v")


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def release_checksums(repo, version, assets, github):
    """Return {file name: sha256}, or None if the release has no checksums file."""
    names = [name for name in assets if name.endswith("checksums.txt")]
    if not names:
        return None
    if len(names) > 1 or not re.fullmatch(FILENAME, names[0]):
        raise UpdateError(f"unexpected checksums files {sorted(names)}")
    text = github.text(f"{OWNER_URL}{repo}/releases/download/v{version}/{names[0]}")
    checksums = {}
    for line in text.splitlines():
        match = CHECKSUM_LINE.fullmatch(line)
        if not match or match[2] in checksums:
            raise UpdateError(f"unexpected line in {names[0]}: {line!r}")
        checksums[match[2]] = match[1]
    return checksums


def resolve(source, version, assets, checksums, github):
    """Return the url and sha256 of source at the new version."""
    if source.asset is None:
        # GitHub generates source archives, so a checksums file does not list them.
        url = source.url.replace(f"v{source.version}.tar.gz", f"v{version}.tar.gz")
        return url, github.sha256(url)

    asset = source.asset.replace(source.version, version)
    if asset not in assets:
        raise UpdateError(f"release v{version} has no asset {asset}")
    url = f"{OWNER_URL}{source.repo}/releases/download/v{version}/{asset}"
    sha256 = github.sha256(url)
    if checksums is not None and checksums.get(asset) != sha256:
        raise UpdateError(f"{asset} does not match the release checksums file")
    return url, sha256


if __name__ == "__main__":
    sys.exit(main())
