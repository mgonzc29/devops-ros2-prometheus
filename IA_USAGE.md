# Uso de IA

Registro de los prompts empleados para generar el entorno reproducible en Docker de ROS 2 Jazzy,
añadir node_exporter y conectar Alertmanager con Discord. Se añaden también declaraciones de uso y promts para las task de la práctica.
En caso de no especificarse se ha hecho uso del modelo DeepSeek V4.1, gratuito y abierto en Open Code. Algunos de los promts añadidos a este archivo han sido generados por el propio modelo para agrupar varias peticiones realizadas al planear la tarea.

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

## Prompt: Alertmanager y webhook de Discord

```text
Conecta Alertmanager al stack de monitoring y envía las alertas a un webhook de Discord. Usa el
receptor nativo de Discord, sin contenedores puente, y guarda la URL del webhook en un fichero
secreto local fuera de Git que se monte en el contenedor. Conecta Prometheus con Alertmanager y
añade una única regla de prueba que se dispare cuando el uso de CPU supere el 80 % durante 30 s.
Verifica el flujo Prometheus → Alertmanager → Discord, deja una plantilla del secreto en el repo
y actualiza la documentación.
```

## Task A: instrumentación de robot_monitor (TODO 1–4)

Se hizo uso del siguiente promt para la instrumentación.

```text
Completa robot_monitor.py para exponer en Prometheus las métricas de la Tarea A
(velocidades, comandos inválidos, timestamp, duración del callback, batería y
errores). Reutiliza los límites del controlador, valida JSON y valores no
finitos, gestiona reinicios del controlador y evita alertas falsas al inicio.
```

## Task B: Rellenado de la tabla de consultas

Aquí se hizo uso del chatbot de Gemini con el modelo Hydrogen. No se hizo uso de ningún promt concreto, se fueron pasando las consultas que se deseaba hacer y preguntando sobre ellas.


## Task C: Generación de dashboard

Aquí se hizo uso del chatbot de Gemini con el modelo Hydrogen. No se hizo uso de ningún promt concreto, se fue realizando consultas a medida que surgían durante el uso de la interfaz gráfica.

## Task D: Reglas de alerta (TODO 5)

Se hizo uso del siguiente promt para completar las reglas de alerta.

```text
Completa monitoring/alert_rules.yml con las cinco alertas de la Tarea D
(exportador caído, comandos inválidos, pérdida de comunicación, batería baja y
frecuencia alta), con su persistencia y severidad. Deja la regla de CPU de
node_exporter en un grupo separado, añade anotaciones descriptivas y valida el
fichero con promtool.
```

## Task F: Prueba de regresión y CI (TODO 6–7)

Se hizo uso del siguiente promt para cerrar el ciclo Shift Right–Shift Left.

```text
Crea una prueba de regresión con pytest para el controlador que verifique que
rechaza comandos inválidos (fuera de ±1 m/s / ±2 rad/s o no finitos). No modifiques
el código de producción. Añade tests_require a setup.py, documenta cómo ejecutarla
y crea un workflow de GitHub Actions que compile, ejecute los tests y valide las
reglas de Prometheus con promtool.
```