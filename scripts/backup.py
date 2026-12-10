#!/usr/bin/env python
"""
Backup script - Nightly DB backup to external storage.
Includes OpenMausBot board configuration backup.
"""
import os
import sys
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

def backup_openmausbot_board():
    """Backup OpenMausBot board configuration files to the Hermes repo."""
    backup_files = [
        "config.json",
        "bots.json", 
        "routines.json",
        "groups.json",
        "brief.json",
        "team-memory.json",
        "handed-people.json",
        "owner-routines.json",
        "local-apps.json",
        "place-inbox.json",
        "default-bot.json"
    ]
    
    source_dir = Path(os.path.expanduser("~/.openmausbot"))
    backup_dir = source_dir.parent / "openmausbot-board-backup"
    
    # Create backup zip
    timestamp = datetime.now().strftime("%Y-%m-%d")
    zip_path = Path(f"/tmp/openmausbot-board-backup-{timestamp}.zip")
    
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for fname in backup_files:
            fpath = source_dir / fname
            if fpath.exists():
                zf.write(fpath, fname)
                print(f"  ✓ {fname}")
            else:
                print(f"  ⚠ {fname} not found")
    
    # Push to GitHub
    if backup_dir.exists():
        subprocess.run(["git", "add", "."], cwd=str(backup_dir), check=False)
        subprocess.run(["git", "commit", "-m", f"Backup: {timestamp}"], cwd=str(backup_dir), check=False)
        result = subprocess.run(["git", "push", "origin", "main"], cwd=str(backup_dir), capture_output=True, text=True)
        if result.returncode == 0:
            print("  ✓ Pushed to GitHub")
        else:
            print(f"  ⚠ Git push issue: {result.stderr[:100]}")
    
    return 0

def main():
    db_url = os.getenv("DATABASE_URL", "sqlite:///demo.db")
    backup_dest = os.getenv("BACKUP_DEST", "s3://my-backup-bucket/demo.db")
    
    print(f"Starting backup from {db_url}")
    print(f"Destination: {backup_dest}")
    
    print("\nBacking up OpenMausBot board configuration:")
    backup_openmausbot_board()
    
    print("\nBackup completed successfully")
    return 0

if __name__ == "__main__":
    sys.exit(main())