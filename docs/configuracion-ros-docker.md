# Configuración del entorno ROS 2 en Docker

Documento de contexto del proyecto y de las decisiones tomadas para ejecutar la parte ROS 2
de la práctica sin depender de una instalación nativa.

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
  monitorización (Prometheus/Grafana) sigue ejecutándose con su propio `docker-compose.yml`.

No se sustituye Docker por un script: el script es solo un atajo que invoca `docker compose` y
prepara variables de entorno y el workspace.

## 3. Arquitectura de la configuración

```text
Host Ubuntu 26.04
├── contenedor ros2dev (imagen ros:jazzy, network host)
│   ├── command_publisher  --> /cmd_vel
│   ├── robot_controller   --> /robot/status
│   └── robot_monitor      --> HTTP /metrics en 127.0.0.1:8000
├── contenedor Prometheus  --> raspa 127.0.0.1:8000, escucha 127.0.0.1:9090
└── contenedor Grafana     --> escucha 127.0.0.1:3000
```

Los tres nodos ROS se ejecutan en un único contenedor persistente. Prometheus y Grafana se
levantan por separado desde `monitoring/`.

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

### `IA_USAGE.md`

Registro del prompt usado para generar esta configuración.

## 5. Cómo encaja con la monitorización

`monitoring/docker-compose.yml` (sin cambios) define Prometheus y Grafana en red host:

- Prometheus raspa `127.0.0.1:8000` cada 5 s (job `ros2_robot`).
- Grafana se conecta a Prometheus en `http://127.0.0.1:9090`.

Al compartir el loopback del host, el `robot_monitor` del contenedor ROS es visible para
Prometheus sin publicar puertos ni tocar la configuración de scraping.

## 6. Uso resumido

```bash
./scripts/ros2.sh build      # imagen + compilación
./scripts/ros2.sh shell      # shell con ROS 2 y workspace
# dentro: ros2 run ros2_observability command_publisher
#         ros2 run ros2_observability robot_controller
#         ros2 run ros2_observability robot_monitor

cd monitoring && docker compose up -d   # Prometheus :9090 y Grafana :3000
./scripts/ros2.sh down
```

## 7. Limitaciones y trabajo pendiente

- De momento el exportador solo expone `ros2_messages_total`; el resto de métricas, las consultas,
  el dashboard, las alertas y la prueba de regresión son los **TODO 1–7** de la práctica.
- La red host simplifica el laboratorio, pero los servicios deben permanecer en loopback y no
  publicarse en Internet.
- Este entorno sirve para ejecutar y observar el sistema simulado; no es un mecanismo de seguridad
  funcional ni sustituye a un IDS.
