"""One-time native release assembly for the reviewed headless skill candidate.

Run from a clean, existing skills-dev checkout with the pinned candidate fetched.
This script does not commit, push, install, activate or change application services.
It writes only the two new immutable releases, ZIPs and normal release metadata.
Use the existing skills-release.ps1 Verify and publish-skills.ps1 workflow afterward.
The transport chunks and this script are staging-only, never release-tree files.
"""
import hashlib
import io
import json
import re
import stat
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

BASE = "90bccd6a0da02580fc3e5b05c28bafd48c002b28"
STAGED = "04436bd5bb4893d42584b7d7cad0826110139c13"
DEV = "end-to-end-implementation"
RUN = "agent-notifier-run"
DEV_VERSION = "30.4.12"
RUN_VERSION = "1.9.15"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def git(*args):
    return subprocess.check_output(["git", *args])

def staged(path):
    return git("show", STAGED + ":" + path)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def checksum_map(raw):
    out = {}
    for line in raw.decode("utf-8").splitlines():
        h, sep, name = line.partition("  ")
        require(sep and re.fullmatch(r"[a-f0-9]{64}", h) and name not in out,
                "invalid checksum entry")
        relative = PurePosixPath(name)
        require(relative.as_posix() == name and not relative.is_absolute() and
                all(p not in ("", ".", "..") for p in relative.parts) and
                not any(c in name for c in "\\:\x00\r\n"), "unsafe checksum path")
        out[name] = h
    return out

def archive_files(data, root):
    files = {}
    folded = set()
    size = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for entry in archive.infolist():
            name = entry.filename
            relative = PurePosixPath(name)
            parts = relative.parts
            require(entry.orig_filename == name and relative.as_posix() == name and
                    not relative.is_absolute() and len(parts) > 1 and parts[0] == root and
                    all(part not in ("", ".", "..") and not part.endswith((".", " ")) and
                        not any(ord(c) < 32 or c in '\\:*?"<>|' for c in part) and
                        not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part)
                        for part in parts) and not entry.is_dir() and
                    not entry.flag_bits & 1 and
                    stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG),
                    "unsafe archive path: " + name)
            require(name.casefold() not in folded, "duplicate archive name: " + name)
            folded.add(name.casefold())
            size += entry.file_size
            require(size <= 64 * 1024 * 1024 and len(folded) <= 3000, "archive limit")
            files["/".join(parts[1:])] = archive.read(entry)
        require(archive.testzip() is None, "archive CRC failed")
    return files

def verify_source(root, version, data, manifest_name, checksums):
    prefix = f"skills/{root}/releases/{version}/"
    files = archive_files(data, root)
    manifest = json.loads(files[manifest_name])
    require(manifest["version"] == version, "manifest version mismatch")
    require(set(manifest["files"]) == set(files) - {manifest_name}, "manifest coverage mismatch")
    listing = git("ls-tree", "-r", "-z", STAGED, "--", prefix)
    tree = {}
    for item in listing.split(b"\0"):
        if not item:
            continue
        header, path = item.split(b"\t", 1)
        mode, kind, sha = header.decode("ascii").split()
        require(mode == "100644" and kind == "blob", "unexpected source tree type")
        tree[path.decode("utf-8")] = sha
    require(set(tree) == {prefix + n for n in files}, "source tree inventory mismatch")
    for name, raw in files.items():
        full = prefix + name
        h = digest(raw)
        require(checksums.get(full) == h, "source checksum mismatch: " + full)
        require(name == manifest_name or manifest["files"][name] == h,
                "manifest mismatch: " + full)
        git_hash = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        require(tree[full] == git_hash, "Git blob mismatch: " + full)
    return prefix, files

def main():
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    require(Path.cwd().resolve() == root, "run from repository root")
    require(git("branch", "--show-current").decode().strip() == "skills-dev",
            "use skills-dev in the verified existing checkout")
    require(git("rev-parse", "HEAD").decode().strip() == BASE,
            "skills-dev changed; review new head instead of overwriting")
    require(not git("status", "--porcelain=v1"), "working tree is not clean")
    require(git("rev-parse", STAGED).decode().strip() == STAGED, "candidate not fetched")
    git("merge-base", "--is-ancestor", BASE, STAGED)
    evidence = json.loads(staged("release-staging/verification.json"))
    require(evidence["base"] == BASE, "candidate base mismatch")
    index_raw = staged("release-staging/RELEASES.json")
    sums_raw = staged("release-staging/SHA256SUMS")
    readme_raw = staged("release-staging/README.md")
    checksums = checksum_map(sums_raw)
    old_index = json.loads(git("show", BASE + ":RELEASES.json"))
    index = json.loads(index_raw)
    require(index["repository"] == "vaymini-team/skills" and index["visibility"] == "public",
            "unexpected publication scope")
    require(index["releases"][:-2] == old_index["releases"], "prior release index changed")
    require(checksums["README.md"] == digest(readme_raw) and
            checksums["RELEASES.json"] == digest(index_raw), "metadata checksum mismatch")
    old_sums = checksum_map(git("show", BASE + ":SHA256SUMS"))
    for name, h in old_sums.items():
        if name not in ("README.md", "RELEASES.json"):
            require(checksums.get(name) == h, "historical checksum changed: " + name)

    dev_path = f"packages/{DEV}-v{DEV_VERSION}.zip"
    run_path = f"packages/{RUN}-skill-v{RUN_VERSION}.zip"
    dev_zip = staged(dev_path)
    parts = [staged(f"release-staging/{RUN}-skill-v{RUN_VERSION}.zip.part{i:02d}")
             for i in range(1, 4)]
    require([digest(part) for part in parts] == evidence["partHashes"],
            "binary staging part mismatch")
    run_zip = b"".join(parts)
    for name, data in ((dev_path, dev_zip), (run_path, run_zip)):
        h = digest(data)
        require(h == evidence["archiveHashes"][name] == checksums[name],
                "package SHA-256 mismatch: " + name)
        require(any(r["package_path"] == name and r["package_sha256"] == h
                    for r in index["releases"][-2:]), "package index mismatch")
    dp, dev = verify_source(DEV, DEV_VERSION, dev_zip, "MANIFEST.json", checksums)
    rp, run = verify_source(RUN, RUN_VERSION, run_zip, "DISTRIBUTION-MANIFEST.json", checksums)
    pin = json.loads(run["developer-selection.json"])
    require(pin == evidence["developerPin"] and pin["version"] == DEV_VERSION and
            pin["manifest_sha256"] == digest(dev["MANIFEST.json"]) and
            pin["contract_sha256"] == digest(dev["assignment_contract.py"]),
            "bundled Developer selection mismatch")
    bundled = f"modules/developer/releases/{DEV_VERSION}/{DEV}/"
    require({k[len(bundled):]: v for k, v in run.items() if k.startswith(bundled)} == dev,
            "standalone and bundled Developer differ")
    new = {dev_path: dev_zip, run_path: run_zip}
    new.update({dp + name: raw for name, raw in dev.items()})
    new.update({rp + name: raw for name, raw in run.items()})
    for name in new:
        require(not (root / name).exists() and not (root / name).is_symlink(),
                "refusing to overwrite an immutable release: " + name)
    for name, data in new.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    for name, data in (("README.md", readme_raw), ("RELEASES.json", index_raw),
                       ("SHA256SUMS", sums_raw)):
        (root / name).write_bytes(data)
    for name, h in checksums.items():
        require(digest((root / name).read_bytes()) == h,
                "final checkout checksum mismatch: " + name)
    print(json.dumps({"assembled": True, "developer": DEV_VERSION, "run": RUN_VERSION,
                      "source_files": len(dev) + len(run),
                      "package_sha256": evidence["archiveHashes"],
                      "next": "Use existing Verify, commit, publish and SyncLocal workflow."},
                     indent=2))

if __name__ == "__main__":
    main()
