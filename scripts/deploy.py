import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler

from devices import connection, load_routers

dry_run = "--dry-run" in sys.argv
script_dir = Path(__file__).resolve().parent # find parent folder
env = Environment(loader=FileSystemLoader(script_dir/"templates"), trim_blocks=True, lstrip_blocks=True)
template = env.get_template("ospf.j2")

for name, info in load_routers(script_dir/"inventory.yaml").items():
    config = template.render(**info)
    print(f"========== {name}: configuration ==========")
    print(config)
    if dry_run:
        continue

    with ConnectHandler(**connection(info)) as conn:
        output = conn.send_config_set(config.splitlines()) # push configutation to router
        for line in output.splitlines():
            if line.strip().startswith("%"):
                print(f"[FAIL] {line.strip()}")
                sys.exit(1)
    print(f"---------- {name}: router output ----------")
    print(output)