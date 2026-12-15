import json
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
RELEASE_TAG = re.compile(r"v([0-9]+\.[0-9]+\.[0-9]+)")
SHA256 = re.compile(r"sha256:([a-fA-F0-9]{64})")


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
    request = Request(f"https://api.github.com/repos/{owner_and_name}/releases/latest", headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def build_manifest(template, release, current):
    tag = release["tag_name"]
    match = RELEASE_TAG.fullmatch(tag)
    if not match or release["draft"] or release["prerelease"]:
        raise ValueError(f"Expected a stable release tag in the form v1.2.3, got {tag}")

    version = match[1]
    if current and tuple(map(int, version.split("."))) < tuple(map(int, current["version"].split("."))):
        raise ValueError(f"Upstream latest {version} is older than {current['version']}")

    assets = {asset["browser_download_url"]: asset for asset in release["assets"]}
    architecture = {}
    for platform, config in template["autoupdate"]["architecture"].items():
        url = config["url"].replace("$version", version)
        asset = assets.get(url.split("#", 1)[0])
        if not asset or asset["state"] != "uploaded" or asset["size"] <= 0:
            raise ValueError(f"Release {tag} is missing the {platform} asset: {url}")
        digest = SHA256.fullmatch(asset.get("digest") or "")
        if not digest:
            raise ValueError(f"GitHub has no SHA-256 digest for {asset['name']}")

        checksum = digest[1].lower()
        previous = (current or {}).get("architecture", {}).get(platform, {})
        if previous.get("url") == url and previous.get("hash") != checksum:
            raise ValueError(f"SHA-256 changed for the existing URL: {url}")
        architecture[platform] = {"url": url, "hash": checksum}

    manifest = {"version": version, **template}
    manifest["architecture"] = architecture
    return manifest


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_manifest(path, manifest):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)


def main():
    bucket = ROOT / "bucket"
    bucket.mkdir(exist_ok=True)
    failed = False
    for package in sorted((ROOT / "packages").glob("*.json")):
        try:
            path = bucket / package.name
            current = read_json(path) if path.exists() else None
            template = read_json(package)
            release = fetch_latest(template["checkver"]["github"])
            manifest = build_manifest(template, release, current)
            if manifest == current:
                print(f"{package.stem}: {manifest['version']} is up to date")
                continue
            write_manifest(path, manifest)
            print(f"{package.stem}: wrote {manifest['version']}")
        except (OSError, ValueError, KeyError) as error:
            failed = True
            print(f"{package.stem}: {error}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
