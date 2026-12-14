# Container Network Automation

Runs three FRRouting routers in an OSPF area 0 triangle. The `netauto` container manages them over SSH on a dedicated management network. Each router serves one LAN.

## Topology

```mermaid
---
config:
  themeCSS: |
    path.flowchart-link { marker-end: none; }
    path[id$="-netauto-mgmt"], path[id*="-mgmt-"] { stroke-dasharray: 6 4; }
---
block-beta
    columns 8
    space netauto["netauto<br/>172.20.23.10"] space mgmt["mgmt<br/>172.20.23.0/24"] space:4
    space:8
    space:3 r1["R1-1823<br/>172.20.23.11"] space:2 h1["h1<br/>10.118.123.10"] space
    space:8
    space r2["R2-1823<br/>172.20.23.12"] space:3 r3["R3-1823<br/>172.20.23.13"] space:2
    space:8
    space h2["h2<br/>10.118.123.74"] space:3 srv3["srv3<br/>10.118.123.138"] space:2

    netauto -.- mgmt
    mgmt -.- r1
    mgmt -.- r2
    mgmt -.- r3

    r1 -- "L12 · 10.18.23.0/29" --- r2
    r1 -- "L13 · 10.18.23.8/29" --- r3
    r2 -- "L23 · 10.18.23.16/29" --- r3

    r1 -- "LAN1 · 10.118.123.0/26" --- h1
    r2 -- "LAN2 · 10.118.123.64/26" --- h2
    r3 -- "LAN3 · 10.118.123.128/26" --- srv3
```

The dashed links show the SSH management network. Router labels include their management IPs.

## Start the lab

Requires Docker Engine 28 or newer and Docker Compose v2. Run each command from the repository root in Bash. Continue only after the current command succeeds.

Enter the router password without echoing it to the terminal.

```bash
read -rsp $'Router password:\n' NET_PASS
```

Make the password available to Docker Compose.

```bash
export NET_PASS
```

Build the images and start the lab.

```bash
docker compose up -d --build
```

Check that all seven containers are running.

```bash
docker compose ps
```

## Configure and verify

Preview the generated OSPF configuration.

```bash
docker compose exec -T netauto python deploy.py --dry-run
```

Back up the running configurations to `scripts/backups/`.

```bash
docker compose exec -T netauto python backup.py
```

Deploy the generated configuration to the routers.

```bash
docker compose exec -T netauto python deploy.py
```

Verify OSPF and save the configuration if all checks pass.

```bash
docker compose exec -T netauto python verify.py --save
```

## Test connectivity

Ping `h2` from `h1`.

```bash
docker compose exec h1 ping -c 3 10.118.123.74
```

Fetch the **Hello** page from `srv3`.

```bash
docker compose exec h1 wget -qO- http://10.118.123.138
```

Show the router hops from `h1` to `srv3`.

```bash
docker compose exec h1 traceroute -n 10.118.123.138
```

Stop the lab.

```bash
docker compose down
```
