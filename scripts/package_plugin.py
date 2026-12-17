"""Validate the MOSS source package and build a reproducible, local ZIP."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

PROJECT = Path(__file__).resolve().parents[1]
SLUG = "moss-engineering-skill"
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
SKILL = f"skills/{SLUG}/SKILL.md"
POLICY = f"skills/{SLUG}/agents/openai.yaml"
BUNDLED_SCRIPTS = {
    "validate-toolchain.ps1": "scripts/validate-toolchain.ps1",
    "run-security-scan.ps1": "scripts/run-security-scan.ps1",
    "semgrep-integrity.ps1": "scripts/semgrep-integrity.ps1",
    "model_routing.py": "scripts/model_routing.py",
    "runtime_evidence.py": "scripts/runtime_evidence.py",
    "plugin_identity.py": "scripts/plugin_identity.py",
    "task_scan.py": "scripts/task_scan.py",
    "model_dispatch.py": "scripts/model_dispatch.py",
    "P2_TOOLCHAIN_LOCK.yaml": "docs/P2_TOOLCHAIN_LOCK.yaml",
}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_source(source):
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked package path: {path}")
        if path.is_file():
            files[path.relative_to(source).as_posix()] = path.read_bytes()
    return files


def read_bundle(source):
    files = read_source(source)
    for name, relative in BUNDLED_SCRIPTS.items():
        path = source.parent / relative
        if not path.resolve().is_relative_to(source.parent.resolve()) or path.is_symlink():
            raise ValueError(f"Linked package input: {path}")
        target = f"skills/{SLUG}/scripts/{name}"
        canonical = path.read_bytes()
        if target in files and files[target] != canonical:
            raise ValueError(f"Marketplace resource differs from its canonical source: {target}")
        files[target] = canonical
    return files


def validate(files):
    private_id = re.compile(rb"plugins_[a-f0-9]{32}", re.IGNORECASE)
    for filename, contents in files.items():
        decoded = re.sub(rb"\\u00([0-7][a-fA-F0-9])", lambda m: bytes([int(m[1], 16)]), contents)
        if private_id.search(decoded) or private_id.search(filename.encode()):
            raise ValueError("Public bundle contains a private plugin identity")
    manifest = json.loads(files["plugin.json"], object_pairs_hook=unique_fields)
    # The MOSS source profile expects just the canonical portable fields.
    if not isinstance(manifest, dict) or set(manifest) != {"$schema", "name", "version", "description"}:
        raise ValueError("Unexpected portable manifest fields")
    if manifest["$schema"] != SCHEMA or manifest["name"] != SLUG:
        raise ValueError("Incorrect manifest schema or plugin name")
    version = manifest["version"]
    if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version):
        raise ValueError("Expected a three-part numeric release version")
    description = manifest["description"]
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Missing manifest description")

    markdown = files[SKILL].decode("utf-8")
    front_matter = re.match(r"\A---\r?\nname: ([a-z0-9-]+)\r?\ndescription: ([^\r\n]+)\r?\n---\r?\n", markdown)
    if not front_matter or front_matter[1] != SLUG:
        raise ValueError("Invalid MOSS SKILL.md front matter")
    scope = front_matter[2].strip()
    if not 1 <= len(scope) <= 1024 or ": " in scope or " #" in scope:
        raise ValueError("Expected a nonempty plain YAML description")

    skill_dir = SKILL.removesuffix("SKILL.md")
    prefix = (f"{skill_dir}references/", f"{skill_dir}templates/")
    resources = {path for path in files if path.startswith(prefix)}
    if any(not re.fullmatch(r"(?:references|templates)/[a-zA-Z0-9_.-]+\.md", path[len(skill_dir):])
           for path in resources):
        raise ValueError("Public references and templates must be Markdown files")
    expected_groups = ("references/", "templates/")
    if any(not any(path.startswith(skill_dir + group) for path in resources) for group in expected_groups):
        raise ValueError("Missing references or templates directory")
    targets = {skill_dir + target for target in re.findall(r"\]\(((?:references|templates)/[^)\s]+)\)", markdown)}
    if targets != resources:
        missing = sorted(targets - resources)
        unlinked = sorted(resources - targets)
        raise ValueError(f"Broken resource links: {missing}; unlinked package resources: {unlinked}")

    tools = {f"{skill_dir}scripts/{name}" for name in BUNDLED_SCRIPTS}
    if missing_tools := tools - set(files):
        raise ValueError(f"Missing bundled tools: {sorted(missing_tools)}")
    routed_tools = set()
    for name in resources | {SKILL}:
        for target in re.findall(r"\]\((?:\.\./)?scripts/([^)\s]+)\)", files[name].decode("utf-8")):
            routed_tools.add(f"{skill_dir}scripts/{target}")
    if routed_tools != tools:
        raise ValueError("Missing or broken bundled tool routes")
    extra = set(files) - resources - tools - {"plugin.json", SKILL, POLICY}
    if extra:
        raise ValueError(f"Unexpected package paths: {sorted(extra)}")
    policy = files[POLICY].decode("utf-8")
    if not re.search(r"^policy:\r?\n  allow_implicit_invocation: true\r?$", policy, re.MULTILINE):
        raise ValueError("Expected the existing Codex implicit invocation policy")
    return version


def zip_bytes(files):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
        for name, contents in sorted(files.items()):
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, contents)
    return buffer.getvalue()


def publish_local(output, data):
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=output.parent, prefix=".moss-package-", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
        try:
            # A same-directory hard link publishes complete bytes without replacing an existing file.
            os.link(temporary, output)
        except FileExistsError:
            if output.is_symlink() or not output.is_file() or output.read_bytes() != data:
                raise FileExistsError(f"Refusing to replace existing output: {output}") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="validate the bundle and the Marketplace directory without writing")
    mode.add_argument("--output", type=Path, help="destination ZIP; existing different output is preserved")
    mode.add_argument("--materialize-marketplace", action="store_true",
                      help="copy missing canonical resources into the existing plugin directory")
    args = parser.parse_args()
    try:
        source = PROJECT / "plugin"
        files = read_bundle(source)
        version = validate(files)
        if args.check or args.materialize_marketplace:
            installed = read_source(source)
            if args.materialize_marketplace:
                for name in sorted(files.keys() - installed.keys()):
                    publish_local(source / name, files[name])
                installed = read_source(source)
            validate(installed)
            if installed != files:
                raise ValueError("Marketplace directory differs from the validated bundle")
            print(f"PASS: {SLUG} {version}, {len(installed)} Marketplace files validated")
            return 0
        output = args.output or PROJECT / "dist" / f"{SLUG}-{version}.zip"
        output = output.absolute()
        if output.suffix.lower() != ".zip" or output.resolve().is_relative_to(source.resolve()):
            raise ValueError("Choose a .zip output outside the plugin source directory")
        data = zip_bytes(files)
        publish_local(output, data)
        print(f"PASS: {output}")
        print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")
        return 0
    except (KeyError, ValueError, OSError) as error:
        print(f"FAIL: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
