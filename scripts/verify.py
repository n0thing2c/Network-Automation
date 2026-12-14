"""Check OSPF. Every router must learn the loopback and lan of every other router.

OSPF needs up to about 40 seconds to form neighbours, so the check is retried.
"""
import sys
import time

from netmiko import ConnectHandler

from devices import connection, load_routers

ATTEMPTS = 8
routers = load_routers()


def check_once():
    all_ok = True
    for name, info in routers.items():
        with ConnectHandler(**connection(info)) as conn:
            neighbors = conn.send_command("show ip ospf neighbor")
            routes = conn.send_command("show ip route ospf")
            hostname_output = conn.send_command("show running-config | include hostname")

        # check hostname
        hostname_lines = (line.split() for line in hostname_output.splitlines())
        hostname = next(
            (fields[1] for fields in hostname_lines if len(fields) == 2 and fields[0] == "hostname"),
            None,
        )
        expected_hostname = info["hostname"]
        hostname_ok = hostname == expected_hostname
        print(
            f"[{'PASS' if hostname_ok else 'FAIL'}] {name} Hostname: "
            f"expected {expected_hostname}, found {hostname or '<missing>'}"
        )

        actual_routers = set()  # actual router from show ip ospf neighbor
        for line in neighbors.splitlines():
            columns = line.split()
            if len(columns) < 3:
                continue

            state = columns[2].split("/", 1)[0]
            if state == "Full":
                actual_routers.add(columns[0])

        links = set(info["links"])
        expected_routers = set()  # expected router in same links from inventory
        expected_routes = set()   # expected routes that router learn

        for other, other_info in routers.items():
            if other == name:
                continue

            other_loopback = other_info["loopback"]
            if not links.isdisjoint(other_info["links"]):  # check same link
                expected_routers.add(other_loopback)

            expected_routes.add(other_info["lan"])
            expected_routes.add(f"{other_loopback}/32")

        # check FULL state ospf neighbor
        neighbors_ok = expected_routers == actual_routers
        if neighbors_ok:
            full_ids = ", ".join(sorted(actual_routers)) or "none"
            print(f"[PASS] {name} OSPF Neighbors: Full {full_ids}")
        else:
            missing = ", ".join(sorted(expected_routers - actual_routers)) or "none"
            unexpected = ", ".join(sorted(actual_routers - expected_routers)) or "none"
            print(f"[FAIL] {name} OSPF Neighbors: missing {missing}, unexpected {unexpected}")

        # check whether this router learns loopback & lan of every other router
        missing_routes = expected_routes.difference(routes.split())
        routes_ok = not missing_routes
        if routes_ok:
            print(f"[PASS] {name} OSPF Routes: found all {len(expected_routes)} expected prefixes")
        else:
            print(f"[FAIL] {name} OSPF Routes: missing {', '.join(sorted(missing_routes))}")

        all_ok = all_ok and hostname_ok and neighbors_ok and routes_ok

    return all_ok


def save_configs():
    all_saved = True
    for name, info in routers.items():
        with ConnectHandler(**connection(info)) as conn:
            output = conn.save_config(cmd="write memory")

        lines = [line.strip() for line in output.splitlines() if line.strip()]
        errors = [line for line in lines if line.startswith("%")]
        if errors or "[OK]" not in lines:
            detail = " | ".join(errors or lines) or "no response from FRR"
            print(f"[FAIL] {name} Save: {detail}")
            all_saved = False
        else:
            print(f"[PASS] {name} Save")

    return all_saved


save = "--save" in sys.argv

for attempt in range(1, ATTEMPTS + 1):
    if check_once():
        print("\nRESULT: PASS")
        if save and not save_configs():
            sys.exit(1)
        sys.exit(0)

    if attempt < ATTEMPTS:
        time.sleep(10)
else:
    print("\nRESULT: FAIL")
    sys.exit(1)
