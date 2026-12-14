"""save the running configuration of every router into backups/."""
import sys
from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler

from devices import connection, load_routers

backup_dir = Path("backups")
backup_dir.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
all_saved = True

for name, info in load_routers().items():
    hostname = info['hostname']
    with ConnectHandler(**connection(info)) as conn:
        config = conn.send_command("show running-config")

    lines = config.splitlines()
    error = next((line.strip() for line in lines if line.lstrip().startswith("%")), "")
    if error or not config.strip():
        print(f"[FAIL] {hostname} Backup: {error or 'no configuration returned'}")
        all_saved = False
        continue

    path = backup_dir / f"{hostname}-{stamp}.cfg"
    path.write_text(config + "\n")
    print(f"{name}: saved {len(lines)} lines to {path}")

if not all_saved:
    sys.exit(1)
