# Cambios realizados respecto al proyecto original

Documento que recoge los cambios y las decisiones tomadas respecto al proyecto original de la
práctica: ejecutar la parte ROS 2 en Docker sin instalación nativa y añadir node_exporter para
observar los recursos del sistema en Prometheus.

## 1. Contexto del proyecto

La práctica instrumenta una aplicación robótica simulada de ROS 2 para observarla con Prometheus
y Grafana: métricas, consultas PromQL, dashboard, alertas, experimentos y una prueba de regresión
que cierra el ciclo Shift Right–Shift Left.

La práctica está diseñada para **Ubuntu 24.04 + ROS 2 Jazzy**. El equipo de trabajo, sin embargo,
usa **Ubuntu 26.04 con Python 3.14**, donde ROS 2 Jazzy no tiene paquetes oficiales (sus binarios
se publican para Ubuntu 24.04 y Python 3.12). Instalar Jazzy de forma nativa en este host no es
viable ni reproducible.

## 2. Por qué Docker

Se optó por ejecutar ROS 2 dentro de un contenedor por tres motivos:

- **Compatibilidad**: la imagen oficial `ros:jazzy` trae por dentro Ubuntu 24.04 y el entorno que
  la práctica espera, sin tocar el sistema anfitrión.
- **Reproducibilidad**: la misma imagen funciona en cualquier máquina con Docker.
- **Separación de responsabilidades**: el entorno de ejecución de ROS queda aislado y el stack de
  monitorización (Prometheus/Grafana/node_exporter) sigue ejecutándose con su propio
  `docker-compose.yml`.

No se sustituye Docker por un script: el script es solo un atajo que invoca `docker compose` y
prepara variables de entorno y el workspace.

## 3. Arquitectura de la configuración

```text
Host Ubuntu 26.04
├── contenedor ros2dev (imagen ros:jazzy, network host)
│   ├── command_publisher  --> /cmd_vel
│   ├── robot_controller   --> /robot/status
│   └── robot_monitor      --> HTTP /metrics en 127.0.0.1:8000
├── contenedor Prometheus  --> raspa 127.0.0.1:8000 y 127.0.0.1:9100, escucha 127.0.0.1:9090
├── contenedor Alertmanager --> recibe alertas de Prometheus en 127.0.0.1:9093
├── contenedor node_exporter --> métricas del host en 127.0.0.1:9100
└── contenedor Grafana     --> escucha 127.0.0.1:3000
```

Los tres nodos ROS se ejecutan en un único contenedor persistente. Prometheus, Grafana,
node_exporter y Alertmanager se levantan por separado desde `monitoring/`.

## 4. Qué se ha añadido y por qué

### `docker/ros2/Dockerfile`

Imagen basada en `ros:jazzy` con las dependencias de la práctica
(`python3-colcon-common-extensions`, `python3-prometheus-client`, `python3-pytest`).
Así el contenedor puede compilar el paquete y ejecutar el exportador sin instalar nada en el host.

### `docker-compose.ros.yml`

Servicio `ros2dev` con estas decisiones:

- **`network_mode: host`**: imprescindible. ROS 2 usa DDS sobre la red local y el exportador
  escucha en `127.0.0.1:8000`; con red *host* el contenedor comparte el loopback del host, de modo
  que Prometheus (también en red host) puede rasparlo y los nodos se descubren sin configuración extra.
- **`user: "${UID}:${GID}"`**: el contenedor se ejecuta con el usuario del host para que
  `build/`, `install/` y `log/` no queden como `root`.
- **`ROS_DOMAIN_ID`** (por defecto 42): aísla el dominio DDS del resto de entornos. El script lo
  exporta para que todos los nodos coincidan.
- **Volumen `./:/workspace`**: el repositorio se monta dentro del contenedor, por lo que el código
  y los artefactos de compilación viven en el host y son fáciles de inspeccionar.
- **`HOME=/tmp` y `command: sleep infinity`**: contenedor persistente reutilizable para varias shells.

### `scripts/ros2.sh`

Envoltorio mínimo sobre `docker compose` con cuatro acciones:

- `build`: construye la imagen y compila el paquete con `colcon build --symlink-install`.
- `shell`: abre una shell con ROS 2 y el workspace cargados.
- `up` / `down`: arranca o detiene el contenedor.

Existe porque `UID` y `GID` no están exportados por defecto y para no repetir el `source` de ROS
y el `colcon build` en cada sesión. No añade una capa de despliegue distinta.

### `monitoring/docker-compose.yml` y `monitoring/prometheus.yml`: node_exporter

Se añadió un servicio `node-exporter` para exponer las métricas del host (CPU, memoria, disco,
red, carga y tiempo encendido) y un job en Prometheus para recogerlas. Decisiones:

- **`network_mode: host` y `pid: host`**: node_exporter comparte la red y los procesos del host,
  de modo que Prometheus (también en red host) lo alcanza en `127.0.0.1:9100`.
- **Montajes de solo lectura** de `/proc`, `/sys` y `/` en `/host/proc`, `/host/sys` y `/rootfs`:
  sin ellos se mediría el contenedor, no la máquina real.
- **`--web.listen-address=127.0.0.1:9100`**: el endpoint de métricas no tiene autenticación, así
  que se mantiene en loopback.
- **`restart: unless-stopped`**: se recupera si falla o si se reinicia Docker.
- **Job `node_exporter`** en `prometheus.yml` apuntando a `127.0.0.1:9100`: es lo que hace que
  Prometheus raspe estas métricas cada 5 s.

Tras modificar `prometheus.yml` hay que reiniciar Prometheus (`docker compose restart prometheus`),
porque `docker compose up -d` no recarga la configuración.

### `monitoring/alertmanager.yml` y secreto de Discord

Se añadió Alertmanager para enviar las alertas de Prometheus a un canal de Discord. Decisiones:

- **Receptor nativo `discord_configs`**: Alertmanager v0.25 o superior sabe hablar directamente
  con la API de webhooks de Discord; no hace falta un contenedor puente.
- **`webhook_url_file`**: la URL del webhook se lee de
  `monitoring/secrets/discord_webhook_url`, un fichero local ignorado por Git. Se monta en el
  contenedor como solo lectura, de modo que el secreto no queda en el repositorio.
- **`send_resolved: true`**: también se notifica cuando la alerta deja de estar activa.
- **Plantilla simple de Discord**: `title` y `message` personalizados muestran estado, resumen,
  descripción, severidad e instancia, en lugar del volcado de labels del formato por defecto.
- **Agrupación**: `group_by: ['alertname', 'job']`, `group_wait: 10s`, `group_interval: 5m` y
  `repeat_interval: 4h` para no inundar el canal.
- **Regla de prueba `TestHighCpuUsage`** en `alert_rules.yml`: se dispara cuando el uso medio de
  CPU del host supera el 80 % durante 30 s, usando `node_cpu_seconds_total`.
- **Conexión desde Prometheus**: bloque `alerting` en `prometheus.yml` apuntando a
  `127.0.0.1:9093`.
- **`--cluster.listen-address=`**: desactiva el puerto de clustering (9094). Al ser una instancia
  única no se necesita alta disponibilidad y se evita exponer ese puerto en la red local.

El fichero `monitoring/secrets/discord_webhook_url.example` sirve de plantilla. Hay que copiarlo a
`monitoring/secrets/discord_webhook_url` y pegar la URL real del webhook; mientras siga el valor
`REPLACE_ME`, Alertmanager arranca pero Discord rechazará las notificaciones.

### `IA_USAGE.md`

Registro de los prompts usados para generar esta configuración y la ampliación con node_exporter.

## 5. Cómo encaja con la monitorización

`monitoring/docker-compose.yml` define Prometheus, Grafana y node_exporter en red host:

- Prometheus raspa `127.0.0.1:8000` cada 5 s (job `ros2_robot`).
- Prometheus raspa `127.0.0.1:9100` cada 5 s (job `node_exporter`), con métricas de CPU,
  memoria, disco, red y carga del host.
- Prometheus evalúa `alert_rules.yml` y envía las alertas a Alertmanager en `127.0.0.1:9093`.
- Alertmanager agrupa y publica en Discord las alertas cuando pasan a Firing y cuando se resuelven.
- Grafana se conecta a Prometheus en `http://127.0.0.1:9090`.

Al compartir el loopback del host, el `robot_monitor` del contenedor ROS, node_exporter y
Alertmanager son visibles para Prometheus sin publicar puertos en otras interfaces.
node_exporter monta `/proc`, `/sys` y `/` en solo lectura para exponer métricas reales de la
máquina; Alertmanager monta el fichero del webhook de Discord también en solo lectura.

Algunas consultas útiles en Prometheus:

```promql
up{job="node_exporter"}
node_load1
node_memory_MemAvailable_bytes
100 - 100 * node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes
rate(node_cpu_seconds_total{mode!="idle"}[1m])
node_filesystem_avail_bytes
ALERTS{alertstate="firing"}
```

## 6. Uso resumido

```bash
./scripts/ros2.sh build      # imagen + compilación
./scripts/ros2.sh shell      # shell con ROS 2 y workspace
# dentro: ros2 run ros2_observability command_publisher
#         ros2 run ros2_observability robot_controller
#         ros2 run ros2_observability robot_monitor

# Antes de arrancar: copiar monitoring/secrets/discord_webhook_url.example
# a monitoring/secrets/discord_webhook_url y pegar la URL real de Discord.
cd monitoring && docker compose up -d   # Prometheus :9090, Grafana :3000, node_exporter :9100 y Alertmanager :9093
docker compose restart prometheus       # solo tras cambiar prometheus.yml
./scripts/ros2.sh down
```

## 7. Limitaciones y trabajo pendiente

- De momento el exportador solo expone `ros2_messages_total`; el resto de métricas, las consultas,
  el dashboard, las alertas y la prueba de regresión son los **TODO 1–7** de la práctica.
- La red host simplifica el laboratorio, pero los servicios deben permanecer en loopback y no
  publicarse en Internet.
- node_exporter no incorpora autenticación; para leer el host necesita montajes de rutas del
  sistema en solo lectura y, en la práctica, ejecutarse como root dentro del contenedor.
- Alertmanager tampoco tiene autenticación en su UI/API; debe permanecer en loopback. La URL del
  webhook de Discord es un secreto y no se commitea: solo se versiona la plantilla.
- Este entorno sirve para ejecutar y observar el sistema simulado; no es un mecanismo de seguridad
  funcional ni sustituye a un IDS.
