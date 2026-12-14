# Pruebas de regresión

## Requisito

El controlador debe rechazar los comandos de `/cmd_vel` que superen los límites
físicos del robot simulado (±1 m/s lineales, ±2 rad/s angulares) o que no sean
valores finitos (`NaN`, `Inf`). Un comando inválido no debe aplicarse y debe
incrementar el contador interno de errores.

## Fallo que previene

El fallo observado en el experimento E2 es que un comando fuera de rango se trate
como válido (por ejemplo `linear.x = 2.0`). Si eso ocurre, el robot aceptaría
movimientos imposibles y las alertas de comandos inválidos dejarían de ser fiables.

## Prueba

`test_robot_controller.py` instancia `RobotController` y llama directamente a
`command_callback`:

- `(0.3, 0.1)` se acepta sin incrementar `errors`.
- `(2.0, 0)`, `(0, 3.0)`, `NaN` e `Inf` incrementan `errors` en uno.

## Cómo ejecutarla

```bash
colcon test --packages-select ros2_observability
colcon test-result --verbose
```

## Resultado

Los tests pasan en verde y confirman que el controlador mantiene la validación de
comandos.
