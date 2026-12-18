# Operations - Deployment and Updates

Recommended method: **Docker Compose** - single command, no system dependencies beyond Docker, identical environment on every machine.

The standard setup runs **two services on the same machine**:

| Service | Port | Image tag |
|---|---|---|
| Production | `5000` | `ksef-integration-api:stable` |
| Development | `5001` | `ksef-integration-api:latest` |
| TLS proxy (optional) | `443`, `80` | `ksef-ssl-proxy:stable` |

The TLS proxy overlay starts the proxy on 443 and 80 and takes host port 5000 away from
the application, so TLS is the only way in. Add `-f docker/docker-compose.ssl.yml` to
every command below to include it, and keep it on every later command: leaving it out of
one `up -d` publishes 5000 again. See [Deployment - TLS](deployment.md#tls-production)
for certificates and cipher configuration.

> **Keep the project name consistent.** `docker/docker-compose.yml` sets
> `name: ksef-integration-api`, which applies when `-p` is omitted. The commands below
> pass `-p ksef-prod` and `-p ksef-dev` to keep the two stacks apart. Mixing the two
> styles on one machine gives you duplicate stacks fighting over the same ports, and
> since 1.4.1 a different project name also means a different `keys.db` volume, so the
> service comes up with an empty key database. Check what a running deployment uses:
>
> ```bash
> docker inspect ksef-encryptor --format '{{index .Config.Labels "com.docker.compose.project"}}'
> ```

---

## First deployment (Docker)

### Option A - with repository access

```bash
git clone https://github.com/tech-dra-kbj/KSeF-RSA-Encryptor-API.git
cd KSeF-RSA-Encryptor-API

# Builds both images and writes a tar for each. Pass the tag to build.
./docker/build-image.sh stable
./docker/build-image.sh latest

# Equivalent, without the tar archives:
# docker compose -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
#                -f docker/docker-compose.ssl.yml build --pull

# Start both services. Add -f docker/docker-compose.ssl.yml to terminate TLS here:
# it starts the proxy on 443 and takes host port 5000 away from the application.
docker compose -p ksef-prod -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
               -f docker/docker-compose.ssl.yml up -d
docker compose -p ksef-dev  -f docker/docker-compose.yml -f docker/docker-compose.dev.yml up -d
```

### Option B - without repository access (image as tar archive)

Deliver both tar files to the target machine, then:

```bash
docker load -i ksef-integration-api_stable.tar
docker load -i ksef-integration-api_latest.tar
docker load -i ksef-ssl-proxy_stable.tar      # only if terminating TLS here

# Drop the ssl.yml line if TLS is terminated upstream instead.
docker compose -p ksef-prod -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
               -f docker/docker-compose.ssl.yml up -d
docker compose -p ksef-dev  -f docker/docker-compose.yml -f docker/docker-compose.dev.yml up -d
```

---

## Verify after deployment

```bash
docker ps --filter name=ksef
```

Expected - both containers healthy:
```
ksef-encryptor      ksef-integration-api:stable   0.0.0.0:5000->5000/tcp
ksef-encryptor-dev  ksef-integration-api:latest   0.0.0.0:5001->5000/tcp
```

With the TLS overlay, `ksef-encryptor` publishes no host port and `ksef-ssl-proxy`
answers on 443 and 80 instead. Check it through the proxy below rather than on 5000.

```bash
curl http://localhost:5000/health      # only without the TLS overlay
curl http://localhost:5001/health
```

Expected response (both):
```json
{"status":"ok","service":"KSeF Integration API","version":"1.4.1"}
```

With the TLS overlay running, the same check through the proxy:

```bash
curl -sk --resolve "$KSEF_SSL_DOMAIN:443:127.0.0.1" "https://$KSEF_SSL_DOMAIN/health"

# certificate chain and negotiated cipher
echo | openssl s_client -connect localhost:443 -tls1_2 \
  -CAfile docker/certs/ca.crt 2>/dev/null | grep -E "Protocol|Cipher|Verify return code"
```

`Verify return code: 0 (ok)` confirms clients will trust the chain once they have
`docker/certs/ca.crt`.

---

## Updating the service (Docker)

### With repository access

```bash
git fetch --tags origin
git checkout v1.4.1          # a tag, so the deployed state is reproducible

# --pull matters: proxy fixes come from a fresh base image, not from our layers
docker compose -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
               -f docker/docker-compose.ssl.yml build --pull
docker tag ksef-integration-api:stable ksef-integration-api:latest

docker compose -p ksef-prod -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
               -f docker/docker-compose.ssl.yml up -d
docker compose -p ksef-dev  -f docker/docker-compose.yml -f docker/docker-compose.dev.yml up -d --no-deps ksef-encryptor
```

`--no-deps` restarts only the application container without touching other services.
Drop it when the proxy image changed too, otherwise the old proxy keeps running.

On a TLS deployment, moving from 1.4.0 takes host port 5000 away. 1.4.0 published it
alongside 443 because Compose merges `ports`; 1.4.1 overrides them, which is the point of
the fix. Any client still calling `http://host:5000` must move to HTTPS before you
upgrade. Confirm what a deployment publishes today with `docker ps --filter name=ksef`.

Moving from 1.4.0 discards the key database. 1.4.0 kept `keys.db` inside the container
with no volume, so recreating the container loses it, and the named volume 1.4.1 mounts
at `/app/instance` starts empty. Any `kid` a caller cached from `/get_pub_cert` stops
resolving. From 1.4.1 onward the volume carries the database across upgrades.

### Without repository access (tar delivery)

```bash
# On the build machine - writes both tars next to the repository
./docker/build-image.sh stable
# Transfer the tar files to the server

# On the server
docker load -i ksef-integration-api_stable.tar
docker load -i ksef-ssl-proxy_stable.tar

# Keep ssl.yml on a TLS deployment. Leaving it out recreates the application with host
# port 5000 published again, which puts plain HTTP back beside TLS.
docker compose -p ksef-prod -f docker/docker-compose.yml -f docker/docker-compose.prod.yml \
               -f docker/docker-compose.ssl.yml up -d --no-deps ksef-encryptor
docker compose -p ksef-dev  -f docker/docker-compose.yml -f docker/docker-compose.dev.yml up -d --no-deps ksef-encryptor
```

---

## Updating the service (systemd)

```bash
cd /home/ubuntu/KSeF-RSA-Encryptor-API
git pull

source .venv/bin/activate
pip install -r requirements.txt

sudo systemctl restart ksef-encryptor.service
sudo systemctl status ksef-encryptor.service
```

`pip install -r` installs and upgrades but never uninstalls, so packages dropped from
`requirements.txt` stay behind. Upgrading in place from 1.4.0 leaves `pyOpenSSL` 23.2.0
and `pytest` in the environment. Recreate it instead when the dependency set changed:

```bash
rm -rf .venv && python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Checking logs

**Docker:**
```bash
docker logs ksef-encryptor     --tail 50 -f   # prod
docker logs ksef-encryptor-dev --tail 50 -f   # dev
docker logs ksef-ssl-proxy     --tail 50 -f   # TLS proxy, HTTP access log
```

The application log carries what the service itself reports, including rejected
requests with their error code - gunicorn runs without an access log, so the HTTP
request lines live in the proxy log instead:

```bash
# what we rejected and why
docker logs ksef-encryptor 2>&1 | grep -oE "code [0-9]{3,4}" | sort | uniq -c | sort -rn

# service faults only, skipping client errors
docker logs -f ksef-encryptor 2>&1 | grep -E "code 23[0-9]{2}|Traceback"

# real traffic, without the health probe every 30 s
docker logs -f ksef-ssl-proxy | grep -v '"GET /health'
```

> Both containers cap their logs at `10m` per file and keep 5 files, set in
> `docker-compose.yml`. Raise the values there if you need deeper history; removing them
> lets the log grow until the disk fills.

**systemd:**
```bash
sudo journalctl -u ksef-encryptor.service -n 50 -f
# or from file:
tail -f /var/log/encrypt_service.log
```

---

## Rollback

**Docker:**
```bash
# Load previous images (if retained)
docker load -i ksef-integration-api_stable_prev.tar
docker load -i ksef-integration-api_latest_prev.tar
docker load -i ksef-ssl-proxy_stable_prev.tar     # only if terminating TLS here

docker compose -p ksef-prod -f docker/docker-compose.yml -f docker/docker-compose.prod.yml up -d --no-deps ksef-encryptor
docker compose -p ksef-dev  -f docker/docker-compose.yml -f docker/docker-compose.dev.yml up -d --no-deps ksef-encryptor
```

**systemd:**
```bash
git checkout <previous-tag>
sudo systemctl restart ksef-encryptor.service
```
