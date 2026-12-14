# Tareas de la práctica

## Tarea A — Instrumentación (TODO 1–4) — Completada

Se completó `src/ros2_observability/ros2_observability/robot_monitor.py` con las
métricas de la Tarea A, reutilizando los límites del controlador
(±1 m/s lineal, ±2 rad/s angular) y rechazando valores no finitos.

### Métricas expuestas

| Métrica | Tipo | Significado |
|---|---|---|
| `ros2_messages_total` | Counter | Mensajes recibidos por topic (`/cmd_vel`, `/robot/status`) |
| `ros2_linear_velocity_mps` | Gauge | Última velocidad lineal válida solicitada |
| `ros2_angular_velocity_radps` | Gauge | Última velocidad angular válida solicitada |
| `ros2_invalid_commands_total` | Counter | Comandos inválidos (no finitos o fuera de rango) |
| `ros2_last_message_timestamp_seconds` | Gauge | Tiempo Unix del último comando recibido |
| `ros2_callback_duration_seconds` | Histogram | Duración de procesamiento del callback de comandos |
| `ros2_robot_battery_percent` | Gauge | Batería simulada |
| `ros2_robot_errors_total` | Counter | Incrementos de errores del controlador observados |

`up` no se define aquí: la genera Prometheus para cada target.

### Decisiones de instrumentación

- **NaN frente a cero.** Las gauges de “último valor” (velocidades, timestamp y
  batería) se inicializan a `NaN` hasta recibir la primera muestra. Así se
  distingue “sin datos” de un valor real: un `0` de batería o de velocidad
  significaría otra cosa. Con `NaN`, expresiones como `battery < 20` o
  `time() - timestamp > 5` son falsas, por lo que no se disparan alertas falsas
  de batería baja ni de pérdida de comunicación al arrancar.
- **Primera muestra de errores.** En el primer `/robot/status` válido solo se
  fija la línea base (`previous_errors`), sin incrementar el Counter. Los
  errores que el controlador ya acumulase antes de arrancar el monitor no se
  cuentan como observados por el exportador.
- **Reinicios del controlador.** Si el valor de `errors` disminuye respecto a la
  muestra anterior, se interpreta como un reinicio del controlador (su contador
  vuelve a 0) y se suma únicamente el valor nuevo. El Counter nunca decrece.
- **Batería como Gauge, no Counter.** La batería sube y baja y se reinicia con
  el controlador; un Counter solo puede crecer, así que no puede representarla.
- **Buckets del histograma.** El callback es trivial (sub-milisegundo), por lo
  que se usa resolución fina entre 0.1 ms y 10 ms para distinguir el
  funcionamiento normal de la sobrecarga; la cola llega hasta 500 ms para
  capturar picos por alta frecuencia. Miden tiempo de procesamiento, no latencia
  extremo a extremo.
- **Timestamp con comandos inválidos.** `ros2_last_message_timestamp_seconds` se
  actualiza con cualquier comando recibido, válido o no, porque refleja
  actividad del enlace; los inválidos se contabilizan aparte en
  `ros2_invalid_commands_total`.
- **Robustez de entrada.** JSON malformado, payload que no es objeto, batería no
  numérica y errores no válidos se registran y se ignoran sin lanzar excepciones.
- **Cardinalidad limitada.** Solo `ros2_messages_total` lleva etiqueta `topic`,
  con dos valores fijos.

## Tarea B — PromQL — Completada

Se completó `docs/consultas.md` con las diez consultas de la práctica y se
verificó cada una contra Prometheus con los nodos y el
stack de monitorización en marcha. Las ventanas temporales se dejaron estabilizar
al menos un minuto antes de interpretar.

## Tarea C — Dashboard Grafana — Completada

Se diseñó el dashboard pedido haciendo uso de la interfaz gráfica de Grafana y se sube el json de exportación generado, que se almacena en `monitoring/dashboard.json`.

## Tarea D — Alertas (TODO 5) — Completada

Se completó `monitoring/alert_rules.yml` con las cinco alertas de la práctica en el
grupo `ros2_runtime`. La regla de CPU de `node_exporter` (`TestHighCpuUsage`) se
mantuvo separada en el grupo `host`, de modo que se evalúa de forma independiente.

## Tarea E — Experimentos controlados — Completada

Se realizaron las pruebas descritas en el README (E1–E6) sobre el sistema simulado.
Tras ejecutarlas se comprobó que las alertas aparecían correctamente en Prometheus,
pasando por los estados Inactive, Pending y Firing según correspondía, y que las
notificaciones llegaban al webhook de Discord a través de Alertmanager.

## Tarea F — Shift Right → Shift Left — Completada

Se convirtió la anomalía de comandos inválidos (E2) en una prueba de regresión:
`test/test_robot_controller.py` instancia `RobotController` y comprueba que un
comando válido no incrementa `errors` mientras que los fuera de rango o no
finitos sí lo hacen. Solo se añadió `tests_require=['pytest']` a `setup.py`, sin
tocar el código de producción. `colcon test` supera las seis pruebas sin fallos y
`.github/workflows/ci.yml` reproduce build, tests y `promtool` en `ros:jazzy`.


