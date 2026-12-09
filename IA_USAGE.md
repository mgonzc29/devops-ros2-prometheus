# Uso de IA

Registro de los prompts empleados para generar el entorno reproducible en Docker de ROS 2 Jazzy
y para añadir node_exporter.

## Prompt: entorno ROS 2 en Docker

```text
Repo: practica_ros2_prometheus. Host Ubuntu 26.04 sin ROS 2; la práctica usa ROS 2 Jazzy (Ubuntu 24.04).
Ya existe monitoring/docker-compose.yml (Prometheus 9090 + Grafana 3000, host network) que raspa 127.0.0.1:8000.

Objetivo: entorno reproducible en Docker para compilar/ejecutar src/ros2_observability con ROS 2 Jazzy sin instalar ROS en el host.

Entregables:
1. docker/ros2/Dockerfile FROM ros:jazzy + python3-colcon-common-extensions, python3-prometheus-client, python3-pytest.
2. docker-compose.ros.yml con servicio `ros2dev`: build de ese Dockerfile, network_mode: host (obligatorio para DDS y endpoint 8000), ROS_DOMAIN_ID=42 configurable, user "${UID}:${GID}", HOME=/tmp, working_dir /workspace, volumen ./:/workspace, command sleep infinity.
3. Script/Makefile mínimo (scripts/ros2.sh build|shell): up -d --build, exec bash, y source /opt/ros/jazzy/setup.bash && colcon build --symlink-install.
4. Sección en README con comandos de uso (monitoring aparte: cd monitoring && docker compose up -d).

Restricciones: no tocar la lógica de los nodos ni monitoring/docker-compose.yml; build/install/log fuera de Git; solo loopback.

Aceptación: compila sin errores con build/install/log a nombre de mi usuario; con los 3 nodos corriendo `curl 127.0.0.1:8000/metrics` responde y el target ros2_robot pasa a UP; `down` limpia.

Flujo: inspecciona README, setup.py y monitoring/docker-compose.yml, muéstrame un plan breve, luego implementa y dame comandos de uso/verificación.
```

## Prompt: node_exporter

```text
Quiero ver en Prometheus métricas de mi sistema (CPU, memoria, disco, red, carga y tiempo
encendido). Ya tengo Prometheus y Grafana funcionando con Docker Compose en monitoring/, pero
no sé cómo hacer que Prometheus lea los recursos de la máquina. Usa node_exporter, intégralo
con el stack existente para que se levante junto al resto con docker compose up -d, configura
Prometheus para que lo recoja automáticamente y verifica que funciona consultando algunas
métricas. Mantenlo accesible solo en local por seguridad y actualiza la documentación.
```
