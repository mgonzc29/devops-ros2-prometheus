# Consultas PromQL

| Objetivo | Consulta | Interpretación |
|---|---|---|
| Disponibilidad | `up{job="ros2_robot"}` | 1 = Prometheus alcanza el exportador; 0 = caído |
| Mensajes acumulados | `sum by (topic) (ros2_messages_total)` | Total acumulado recibido por topic desde que arrancó el nodo |
| Frecuencia de comandos (1 min) | `rate(ros2_messages_total{topic="/cmd_vel"}[1m])` | Comandos/s recibidos de media en el último minuto (≈10) |
| Velocidad lineal y angular | `ros2_linear_velocity_mps` y `ros2_angular_velocity_radps` | Última velocidad válida (Gauge) |
| Comandos inválidos (1 min) | `increase(ros2_invalid_commands_total[1m])` | Inválidos en el último minuto (0 en reposo) |
| Batería | `ros2_robot_battery_percent` | % actual; NaN = sin dato aún |
| Tiempo desde último comando | `time() - ros2_last_message_timestamp_seconds` | Segundos desde el último /cmd_vel; crece si se corta |
| Errores | `ros2_robot_errors_total` (o `increase(...[1m])`) | Errores acumulados / ritmo de errores |
| Percentil 95 del callback | `histogram_quantile(0.95, sum by (le) (rate(ros2_callback_duration_seconds_bucket[5m])))` | 95 % de callbacks tardan menos que ese valor (segundos) |
| Duración media del callback | `rate(ros2_callback_duration_seconds_sum[5m]) / rate(ros2_callback_duration_seconds_count[5m])` | Tiempo medio de procesamiento por callback |
 
