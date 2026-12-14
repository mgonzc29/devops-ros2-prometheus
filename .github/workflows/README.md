# Integración continua

El workflow `.github/workflows/ci.yml` integra la prueba de regresión en GitHub
Actions y valida la configuración de Prometheus.

## Job `ros2-tests`

- **Trigger**: `push` y `pull_request`.
- **Entorno**: contenedor `ros:jazzy` (incluye ROS 2 Jazzy sobre Ubuntu 24.04).
- **Dependencias**: `python3-colcon-common-extensions`, `python3-prometheus-client`,
  `python3-pytest`.
- **Comandos**:
  1. `colcon build --symlink-install`
  2. `colcon test --packages-select ros2_observability`
  3. `colcon test-result --verbose`
- **Criterio de fallo**: el job falla si algún comando devuelve un código distinto
  de cero, es decir, si la compilación o las pruebas fallan.
- **Evidencias**: los logs de `log/latest_test/` se suben como artefacto
  `ros2-test-results`.

## Job `prometheus-config`

Valida la configuración y las reglas de Prometheus con `promtool`, usando la imagen
`prom/prometheus:v3.0.1`:

- `promtool check config /etc/prometheus/prometheus.yml`
- `promtool check rules /etc/prometheus/alert_rules.yml`

Si la configuración es inválida, el job falla antes del despliegue.
