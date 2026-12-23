# To-Do API – ESOF401 Final Project (Group)

[![CI/CD](https://github.com/ravzacitil/esof401-final-project/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ravzacitil/esof401-final-project/actions/workflows/ci-cd.yml)

**Team**

| Name | Student ID | GitHub | Lead for | Reviewer for |
|------|------------|--------|----------|--------------|
| Ravza Çitil | 20222022441 | [@ravzacitil](https://github.com/ravzacitil) | Application and tests, Docker, GitHub Actions | Prometheus + Grafana, Loki + Alloy, demo |
| Hilal Temel | 20222022419 | [@hilaltemel](https://github.com/hilaltemel) | Prometheus + Grafana, Loki + Alloy, demo | Application and tests, Docker, GitHub Actions |

For every tool one member was the lead (responsible for its configuration, testing and fixes)
and the other was the reviewer (read it line by line, ran it and explained it back), so both of
us know all four tools. The design and the report were done together. The full division of
work is described in the project report.

A small to-do list API written in Python (FastAPI) that is packaged with **Docker**,
built, tested and packaged automatically with **GitHub Actions**, monitored with
**Prometheus + Grafana**, and (bonus) has its logs collected in **Grafana Loki**.

| Phase       | Tool                         | Configuration file(s)                                   |
|-------------|------------------------------|---------------------------------------------------------|
| Packaging   | Docker + Docker Compose      | `Dockerfile`, `docker-compose.yml`                      |
| Deployment  | GitHub Actions               | `.github/workflows/ci-cd.yml`                           |
| Monitoring  | Prometheus + Grafana         | `monitoring/prometheus.yml`, `monitoring/alert_rules.yml`, `grafana/` |
| Logging (bonus) | Grafana Loki + Grafana Alloy | `logging/loki-config.yml`, `logging/config.alloy`  |

## Architecture

![Architecture](docs/architecture.png)

```mermaid
flowchart LR
    dev[Developer] -- git push --> gh[GitHub repository]
    gh --> ci[GitHub Actions<br/>build → test → package]
    ci -- docker push --> ghcr[(GitHub Container<br/>Registry)]

    subgraph compose[docker compose]
        app[To-Do API<br/>FastAPI :8000]
        prom[Prometheus :9090]
        loki[Loki :3100]
        alloy[Grafana Alloy]
        graf[Grafana :3000]
    end

    user[User / traffic script] -- HTTP --> app
    prom -- scrape /metrics every 5s --> app
    app -- JSON logs on stdout --> alloy
    alloy -- push logs --> loki
    graf -- PromQL --> prom
    graf -- LogQL --> loki
```

## Endpoints

| Method | Path               | Description                                   |
|--------|--------------------|-----------------------------------------------|
| GET    | `/health`          | Application status and uptime                 |
| GET    | `/todos`           | List to-dos (`?slow=true` simulates a slow call) |
| POST   | `/todos`           | Create a to-do: `{"title": "..."}`            |
| DELETE | `/todos/{id}`      | Delete a to-do (404 if it does not exist)     |
| GET    | `/metrics`         | Prometheus metrics                            |

Interactive API docs: <http://localhost:8000/docs>

## Requirements

- Docker Desktop (or Docker Engine) with Docker Compose v2
- 8 GB RAM is enough
- Optional, for running tests locally: Python 3.12

## How to run

1. Clone the repository and enter the folder:

   ```bash
   git clone https://github.com/ravzacitil/esof401-final-project.git
   cd esof401-final-project
   ```

2. Create your `.env` file and put the team members' names and student IDs in it:

   ```bash
   cp .env.example .env
   ```

3. Start the application and all tools:

   ```bash
   docker compose up -d --build
   ```

4. Generate traffic (normal requests, errors and slow requests):

   ```bash
   ./scripts/generate_traffic.sh
   ```

5. Open the tools:

   | Tool        | URL                          | Login                          |
   |-------------|------------------------------|--------------------------------|
   | To-Do API   | <http://localhost:8000/docs> | –                              |
   | Prometheus  | <http://localhost:9090>      | –                              |
   | Grafana     | <http://localhost:3000>      | `admin` / password from `.env` |
   | Alloy UI    | <http://localhost:12345>     | –                              |

   The dashboard is in Grafana under **Dashboards → ESOF401 → To-Do API**.

6. Stop everything:

   ```bash
   docker compose down
   ```

   Add `-v` to also delete the stored metrics, logs and Grafana data.

## Running the tests locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```
## Monitoring and Logging

### Metrics with Prometheus

The app shows its numbers at `/metrics`: how many requests came in, which status code
they returned and how long they took. Prometheus collects these numbers every 5 seconds
(`monitoring/prometheus.yml`). It finds the app by its service name, `app:8000`, on the
Docker Compose network.

### Alert rules

The rules are in `monitoring/alert_rules.yml`:

- **AppDown**: the app does not answer for 30 seconds.
- **HighErrorRate**: more than 20% of requests return an error (4xx or 5xx) for 1 minute.
- **SlowResponses**: the 95th percentile (p95) response time is above 1 second for 1 minute.

You can see them in Prometheus under **Alerts** (<http://localhost:9090/alerts>).

### Grafana dashboard

Grafana loads its data sources and the dashboard automatically from files when it starts
(provisioning), so nothing has to be set up by hand. The dashboard has:

- four summary boxes: app status, requests per second, error rate and to-dos created
- a graph of requests by endpoint and status code
- a graph of response time (p50 and p95)
- a logs panel that can be filtered by level and searched by text

### Logs with Loki and Alloy

The app writes every log line as JSON. Grafana Alloy reads the logs of the app container,
turns the `level` field (info, warning, error) into a label and sends the logs to Loki.
Loki keeps them for 7 days. To see only the errors, open Grafana → Explore → Loki and run:

```text
{container="todo-app", level="error"}
```

We chose Loki instead of the ELK stack because Loki indexes only the labels, not the whole
log text. It needs much less memory, so it runs easily on a laptop, and its logs appear in
the same Grafana as the metrics.

## Useful queries

Prometheus (PromQL):

```text
sum by (path, status) (rate(http_requests_total[1m]))
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[1m])))
sum(rate(http_requests_total{status=~"4..|5.."}[1m])) / sum(rate(http_requests_total[1m]))
histogram_quantile(0.95, sum by (le, path) (rate(http_request_duration_seconds_bucket[1m])))

```

Loki (LogQL), in Grafana → Explore → Loki:

```text
{container="todo-app", level="error"}
{container="todo-app"} |= "slow request"
{container="todo-app"} | json | status >= 400
sum(count_over_time({container="todo-app", level="error"}[5m]))
sum by (level) (count_over_time({container="todo-app"}[5m]))

```

## CI/CD pipeline

`.github/workflows/ci-cd.yml` runs on every push to `main`:

1. **build** – installs dependencies and checks that the code compiles
2. **test** – runs the pytest tests
3. **package** – builds the Docker image, smoke-tests `/health`, and pushes the image
   to GitHub Container Registry (`ghcr.io/ravzacitil/esof401-final-project`) using the automatic
   `GITHUB_TOKEN` (no secrets are stored in the repository)

## Project structure

```text
app/                    FastAPI application (main.py, logging_config.py)
tests/                  pytest tests
monitoring/             Prometheus scrape config and alert rules
logging/                Loki and Alloy configuration
grafana/provisioning/   Data sources and dashboard provider (loaded at start-up)
grafana/dashboards/     Dashboard JSON
scripts/                Traffic generator
.github/workflows/      GitHub Actions pipeline
```
