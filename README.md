- [Prometheus File Exporter](#prometheus-file-exporter)
- [How to configure](#how-to-configure)
  - [Environment variables](#environment-variables)
  - [Expose the PFE port](#expose-the-pfe-port)
  - [Add extra labels](#add-extra-labels)
- [Try it](#try-it)
  - [Docker-Compose](#docker-compose)
  - [Directly on your system](#directly-on-your-system)
  - [Docker image](#docker-image)
  - [Tests](#tests)
- [Drivers](#drivers)
  - [DriverLocal](#driverlocal)
  - [Write your own driver](#write-your-own-driver)
    - [Make it available for PFE](#make-it-available-for-pfe)
    - [Use your configuration in your driver's code](#use-your-configuration-in-your-drivers-code)
    - [Override get_metrics()](#override-get_metrics)

# Prometheus File Exporter

Prometheus File Exporter is a Prometheus exporter to monitor file state.

PFE exposes 3 metrics:

- **file_stat_count** (File count for the service)
- **file_stat_last_modification_time** (Unix timestamp corresponding to the last file modification for the service)
- **file_stat_last_file_size** (Size in bytes of the latest modified file for the service)

PFE is useful to monitor your backup directory.

```python
# HELP file_stat_count File count for the service
# TYPE file_stat_count gauge
file_stat_count{service="backup_for_my_service"} 1.0
file_stat_count{service="backup_for_my_other_service"} 2.0
# HELP file_stat_last_modification_time Unix timestamp corresponding to the last file modification for the service
# TYPE file_stat_last_modification_time gauge
file_stat_last_modification_time{service="backup_for_my_service"} 1.64916739e+09
file_stat_last_modification_time{service="backup_for_my_other_service"} 1.649167313e+09
# HELP file_stat_last_file_size Size in bytes of the latest modified file for the service
# TYPE file_stat_last_file_size gauge
file_stat_last_file_size{service="backup_for_my_service"} 0.0
file_stat_last_file_size{service="backup_for_my_other_service"} 9.0

```

# How to configure

## Environment variables

Use environnement variables to override default settings, you can edit them in `env/pfe.env`:

| Name                   | Default    | Description                           |
|------------------------|------------|---------------------------------------|
| SCRAP_INTERVAL_SECONDS | 60         | Interval between two metrics update   |
| EXPORTER_PORT          | 9000       | Port to expose metrics in container   |
| YAML_CONFIG_PATH       | config.yml | PATH of PFE configuration file        |
| LOG_LEVEL              | INFO       | `DEBUG` logs the values at each fetch |

## Expose the PFE port

Create a `docker-compose.override.yml` with the following lines to expose the port 9000 on your system.

```yaml
# docker-compose.override.yml
services:
  pfe:
    ports:
      - 9000:9000
```

## Add extra labels

`extra_labels_definition` is a dict that contains key value labels that will be assigned to all your exposed `services`.

A declared label value can be overrided on a particular service by declaring `extra_labels`.

> NB: Extra labels in services need to be declared in `extra_labels_definition`. It means that you have to declare **all** your extra_labels in `extra_labels_definition`

```yaml
#config.yml
---
extra_labels_definition:
  foo: default_bar

services:
  backup_for_my_service:
    driver:
      name: DriverLocal
      config:
        path: ./test_data/backup_for_my_service/*.sql.gz
    extra_labels:
      foo: bar

  backup_for_my_other_service:
    driver:
      name: DriverLocal
      config:
        path: ./test_data/backup_for_my_other_service/*.tar.bz2
```

This will produce the following metrics:
```python
# HELP file_stat_count File count for the service
# TYPE file_stat_count gauge
file_stat_count{foo="default_bar",service="backup_for_my_other_service"} 2.0
file_stat_count{foo="bar",service="backup_for_my_service"} 1.0
```


# Try it

## Docker-Compose

A `docker-compose.yml` with Prometheus File Exporter is available.
For demo purpose, `test.docker-compose.yml` can be used to expose a Prometheus and Grafana service.

Dashboards and Alerts are in `./docker`.


Let's try with: 
```bash
docker-compose -f docker-compose.yml -f test.docker-compose.yml up
```

Grafana is exposed on [localhost:3000](http://localhost:3000/d/pfe/prometheus-file-exporter)  
Prometheus on [localhost:9090](http://localhost:9090)  
Exporter on [localhost:9000](http://localhost:9000)  

> Use docker-compose.yml to override environnement variables and configure PFE

Examples:
![Full dashboard](media/grafana_dashboard.png)
![Dashboard by services](media/dashboard_by_services.png)

## Directly on your system

You need [uv](https://docs.astral.sh/uv/); it installs Python 3.15 and the dependencies.

Let's try with:
```bash
uv run python -m src.exporter
```
> Use `export` to set environnement variables and configure PFE


## Docker image

CI publishes the image to GHCR: `latest` from `main`, and `X.Y.Z` / `X.Y` from `vX.Y.Z` tags.
Before publishing, [Trivy](https://trivy.dev) fails the build on fixable HIGH/CRITICAL vulnerabilities and [dive](https://github.com/wagoodman/dive) on wasted image space.

```bash
docker run -p 9000:9000 \
  -v ./config.yml:/opt/exporter/config.yml:ro \
  -v /home/backup:/home/backup:ro \
  ghcr.io/a-belhadj/prometheusfileexporter:latest
```

> The container runs as `nobody`. If this user cannot read your files, they are not counted (the count drops to 0).
> In that case, run the container with a user that can read them (`--user`, or `user:` in docker-compose).

## Tests

```bash
uv run python -m pytest tests
```

# Drivers

PFE has been designed to support multiple drivers. You can write your own driver to track file on a cloud provider, or whatever you want.

## DriverLocal

DriverLocal is for local file monitoring.

This `config.yml` will track the `.sql.gz` and `.tar.bz2` files of two directories.

```yaml
#config.yml
---
services:
  backup_for_my_service:
    driver:
      name: DriverLocal
      config:
        path: ./test_data/backup_for_my_service/*.sql.gz

  backup_for_my_other_service:
    driver:
      name: DriverLocal
      config:
        path: ./test_data/backup_for_my_other_service/*.tar.bz2

```

## Write your own driver

Create a file `my_driver.py` in `src/drivers/`. Starting with driver_quickstart.py is recommended.

```bash
cp src/drivers/driver_quickstart.py src/drivers/mydriver.py
```

### Make it available for PFE

First, rename your class in `src/drivers/mydriver.py`.

```diff
 from src.drivers.driver_interface import DriverInterface
 
-class DriverQuickstart(DriverInterface):
+class MyDriver(DriverInterface):
 
     # Overriding the constructor is optional
     # def __init__(self, driver_config):
```

Then, add it in `src/drivers/__init__.py`

```diff
 from .driver_local import DriverLocal
+from .mydriver import MyDriver
```

You can now use `MyDriver` in your `config.yml`

> NB: A Python logger is available with `self.logging`
> 
### Use your configuration in your driver's code

You can access all your driver's configuration with `self.driver_config`.  
It means that if your configuration file is: 
```yml
#config.yml
---
services:
  backup_for_my_other_service:
    driver:
      name: MyDriver
      config:
        foo: bar
```

You can get the value of `foo` in your driver with:
```python
foo = self.driver_config['foo']
```


### Override get_metrics()

Override the `get_metrics` method and make it return a dict with the following keys:

- latest_backup_timestamp
- latest_backup_size
- backup_count

Now, use your favorites library/API to gather your values.

```python
def get_metrics(self):
    files = my_client.list_files()  # your API, add its library with `uv add`
    latest = max(files, key=lambda f: f.modified_at, default=None)
    return {
        "backup_count": len(files),
        "latest_backup_timestamp": latest.modified_at.timestamp() if latest else 0,
        "latest_backup_size": latest.size if latest else 0,
    }
```

