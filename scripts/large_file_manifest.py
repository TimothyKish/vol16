import argparse
import json
import os
import shutil

##Usage examples
#python large_file_manifest.py
#python large_file_manifest.py --stage "C:\Users\timot\Desktop\VOL15_LARGE_FILE_DOWNLOAD" --dry-run
#python large_file_manifest.py --stage "C:\Users\timot\Desktop\VOL15_LARGE_FILE_DOWNLOAD" --move

THRESHOLD_MB = 45
VOLUME_ROOT_MARKERS = ["lakes", "configs", "scripts"]
SKIP_DIRS = {
    ".git",
    ".lake",
    "lake-packages",
    "venv",
    ".venv",
    "media",
    "__pycache__",
}


def find_volume_root(start_path):
    """Walk upward until we find a directory containing volume markers."""
    path = os.path.abspath(start_path)
    while True:
        if any(os.path.isdir(os.path.join(path, m)) for m in VOLUME_ROOT_MARKERS):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError("Could not locate volume root.")
        path = parent


def scan_large_files(volume_root):
    """Return list of files >= threshold MB with relative paths, skipping toolchain dirs."""
    results = []
    for root, dirs, files in os.walk(volume_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            full = os.path.join(root, f)
            size_mb = os.path.getsize(full) / (1024 * 1024)
            if size_mb >= THRESHOLD_MB:
                rel = os.path.relpath(full, volume_root)
                results.append(
                    {"path": rel.replace("\\", "/"), "size_mb": round(size_mb, 2)}
                )
    return sorted(results, key=lambda x: x["path"])


def write_manifest(volume_root, manifest):
    out_path = os.path.join(volume_root, "large_file_manifest.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[OK] Wrote manifest ({len(manifest)} files): {out_path}")


def write_markdown(volume_root, manifest):
    out_path = os.path.join(volume_root, "LARGE_FILE_DOWNLOAD.md")

    md = []
    md.append("# LARGE_FILE_DOWNLOAD.md")
    md.append(f"### Auto-generated manifest of sovereign lakes >={THRESHOLD_MB} MB\n")
    md.append("This file was generated automatically by `large_file_manifest.py`.\n")
    md.append("---\n")
    md.append("# Download Location (Google Drive)\n")
    md.append("**PLACEHOLDER — INSERT GOOGLE DRIVE LINK HERE**\n")
    md.append("```\n<INSERT HERE LINK>\n```\n")
    md.append("---\n")
    md.append("# Required Large Files\n")
    md.append("Each entry lists the relative path and size.\n")
    md.append("---\n")

    groups = {}
    for entry in manifest:
        top = entry["path"].split("/")[0]
        groups.setdefault(top, []).append(entry)

    for group, items in groups.items():
        md.append(f"## {group}\n")
        md.append("```\n")
        for e in items:
            md.append(f"{e['path']:70s} {e['size_mb']} MB")
        md.append("```\n---\n")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    print(f"[OK] Wrote Markdown: {out_path}")


def stage_files(volume_root, manifest, dest_root, move=False, dry_run=False):
    """Copy or move manifest files to dest_root while preserving relative paths."""
    dest_root = os.path.abspath(dest_root)
    action = "MOVE" if move else "COPY"
    total_mb = sum(e["size_mb"] for e in manifest)
    print(f"\n[{action}{' DRY-RUN' if dry_run else ''}] {len(manifest)} files ({total_mb:.1f} MB) -> {dest_root}")

    for e in manifest:
        src = os.path.join(volume_root, e["path"].replace("/", os.sep))
        dst = os.path.join(dest_root, e["path"].replace("/", os.sep))
        if dry_run:
            print(f"  would {action.lower()}: {e['path']} ({e['size_mb']} MB)")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if move:
            shutil.move(src, dst)
        else:
            shutil.copy2(src, dst)

    if not dry_run:
        print(f"[OK] Staging complete: {dest_root}")


def main():
    parser = argparse.ArgumentParser(
        description="Build large-file manifest and optionally stage files for Google Drive."
    )
    parser.add_argument(
        "--stage",
        metavar="DEST_DIR",
        help="Copy manifest files into DEST_DIR preserving relative paths.",
    )
    parser.add_argument(
        "--move",
        action="store_true",
        help="Move files instead of copying when --stage is set (clears them from repo).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview staged files without copying or moving anything.",
    )
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    volume_root = find_volume_root(script_dir)
    print(f"Volume root detected: {volume_root}")

    manifest = scan_large_files(volume_root)
    write_manifest(volume_root, manifest)
    write_markdown(volume_root, manifest)

    if args.stage:
        stage_files(
            volume_root,
            manifest,
            args.stage,
            move=args.move,
            dry_run=args.dry_run,
        )


if __name__ == "__main__":
    main()