import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
RELEASE_TAG = re.compile(r"v([0-9]+\.[0-9]+\.[0-9]+)")
PREVIEW_TAG = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+-(?:alpha|beta|rc)\.[0-9]+")
SHA256 = re.compile(r"sha256:([a-fA-F0-9]{64})")


def fetch_json(url, headers):
    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_latest(repository):
    owner_and_name = repository.removeprefix("https://github.com/")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", owner_and_name, flags=re.ASCII):
        raise ValueError(f"Invalid GitHub repository: {repository}")

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "awesome-scoop-bucket",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    releases_url = f"https://api.github.com/repos/{owner_and_name}/releases"
    try:
        latest = fetch_json(f"{releases_url}/latest", headers)
    except HTTPError as error:
        if error.code != 404:
            raise
    else:
        # Some projects publish preview tags without GitHub's prerelease flag.
        if not latest["prerelease"] and not PREVIEW_TAG.fullmatch(latest["tag_name"]):
            return latest

    releases = fetch_json(f"{releases_url}?per_page=100", headers)
    return max(
        (
            release
            for release in releases
            if not release["draft"] and not release["prerelease"] and RELEASE_TAG.fullmatch(release["tag_name"])
        ),
        key=lambda release: tuple(map(int, release["tag_name"][1:].split("."))),
        default=None,
    )


def asset_sha256(asset, url):
    digest = asset.get("digest")
    if digest:
        match = SHA256.fullmatch(digest)
        if not match:
            raise ValueError(f"Invalid GitHub SHA-256 digest for {asset['name']}")
        return match[1].lower()

    checksum = hashlib.sha256()
    size = 0
    request = Request(url, headers={"User-Agent": "awesome-scoop-bucket"})
    with urlopen(request, timeout=60) as response:
        while chunk := response.read(1024 * 1024):
            checksum.update(chunk)
            size += len(chunk)
    if size != asset["size"]:
        raise ValueError(f"Incomplete download for {asset['name']}: {size} of {asset['size']} bytes")
    return checksum.hexdigest()


def build_manifest(template, release, current):
    tag = release["tag_name"]
    match = RELEASE_TAG.fullmatch(tag)
    if not match or release["draft"] or release["prerelease"]:
        raise ValueError(f"Expected a stable release tag in the form v1.2.3, got {tag}")

    version = match[1]
    if current:
        current_base = current["version"].split("-", 1)[0]
        if tuple(map(int, version.split("."))) < tuple(map(int, current_base.split("."))):
            raise ValueError(f"Upstream latest {version} is older than {current['version']}")

    assets = {asset["browser_download_url"]: asset for asset in release["assets"]}
    architecture = {}
    for platform, config in template["autoupdate"]["architecture"].items():
        url = config["url"].replace("$version", version)
        download_url = url.split("#", 1)[0]
        asset = assets.get(download_url)
        if not asset or asset["state"] != "uploaded" or asset["size"] <= 0:
            raise ValueError(f"Release {tag} is missing the {platform} asset: {url}")
        checksum = asset_sha256(asset, download_url)
        previous = (current or {}).get("architecture", {}).get(platform, {})
        if previous.get("url") == url and previous.get("hash") != checksum:
            raise ValueError(f"SHA-256 changed for the existing URL: {url}")
        architecture[platform] = {"url": url, "hash": checksum}

    manifest = {"version": version}
    manifest.update({key: value for key, value in template.items() if key not in {"version", "architecture"}})
    manifest["architecture"] = architecture
    return manifest


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_manifest(path, manifest):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)


def main():
    manifests = sorted((ROOT / "bucket").glob("*.json"))
    if not manifests:
        print("No Scoop manifests found in bucket/.", file=sys.stderr)
        return 1

    failed = False
    for path in manifests:
        try:
            current = read_json(path)
            release = fetch_latest(current["checkver"]["github"])
            if release is None:
                print(f"{path.stem}: no stable release yet")
                continue
            manifest = build_manifest(current, release, current)
            if manifest == current:
                print(f"{path.stem}: {manifest['version']} is up to date")
                continue
            write_manifest(path, manifest)
            print(f"{path.stem}: wrote {manifest['version']}")
        except (OSError, ValueError, KeyError) as error:
            failed = True
            print(f"{path.stem}: {error}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
