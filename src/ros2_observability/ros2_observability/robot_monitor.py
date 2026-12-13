"""Exportador Prometheus del sistema ROS 2 simulado.

Decisiones de instrumentación (Tarea A):
- Las gauges de "último valor" se inicializan a NaN para distinguir la
  ausencia de datos de un valor real (un 0 de batería o de velocidad
  significaría otra cosa). Con NaN, reglas como `battery < 20` o
  `time() - timestamp > 5` no disparan antes de la primera muestra.
- Se reutilizan los límites del controlador: lineal ±1 m/s, angular ±2 rad/s,
  y se rechazan valores no finitos.
- Errores del controlador: la primera muestra solo fija la línea base; si el
  contador disminuye se interpreta como reinicio del controlador y se suman
  únicamente los errores observados desde ese reinicio. El Counter nunca baja.
- La batería es un Gauge y no un Counter porque sube y baja y se reinicia;
  un Counter solo puede crecer, así que no puede representarla.
- Buckets del histograma finos (0.1 ms–10 ms) porque el callback es trivial;
  la cola hasta 500 ms cubre picos por alta frecuencia. Miden el tiempo de
  procesamiento, no la latencia extremo a extremo.
"""

import json
import math
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from prometheus_client import Counter, Gauge, Histogram, start_http_server

LINEAR_LIMIT = 1.0
ANGULAR_LIMIT = 2.0

MESSAGES = Counter('ros2_messages_total', 'ROS 2 messages received', ['topic'])

# TODO 1: definir las demás métricas del README.
LINEAR_VELOCITY = Gauge(
    'ros2_linear_velocity_mps',
    'Last requested linear velocity in m/s',
)
ANGULAR_VELOCITY = Gauge(
    'ros2_angular_velocity_radps',
    'Last requested angular velocity in rad/s',
)
INVALID_COMMANDS = Counter(
    'ros2_invalid_commands_total',
    'Invalid commands observed (non-finite or out of range)',
)
LAST_MESSAGE_TIMESTAMP = Gauge(
    'ros2_last_message_timestamp_seconds',
    'Unix time of the last command received',
)
CALLBACK_DURATION = Histogram(
    'ros2_callback_duration_seconds',
    'Processing duration of the command callback',
    buckets=(0.0001, 0.00025, 0.0005, 0.001, 0.0025, 0.005,
             0.01, 0.025, 0.05, 0.1, 0.25, 0.5),
)
BATTERY_PERCENT = Gauge(
    'ros2_robot_battery_percent',
    'Simulated robot battery percentage',
)
ROBOT_ERRORS = Counter(
    'ros2_robot_errors_total',
    'Controller error increments observed',
)

# TODO 2: estado antes de recibir mensajes (NaN = sin dato, distinto de 0).
LINEAR_VELOCITY.set(math.nan)
ANGULAR_VELOCITY.set(math.nan)
LAST_MESSAGE_TIMESTAMP.set(math.nan)
BATTERY_PERCENT.set(math.nan)


class RobotMonitor(Node):
    def __init__(self):
        super().__init__('robot_monitor')
        self.previous_errors = None
        self.command_subscription = self.create_subscription(
            Twist, '/cmd_vel', self.command_callback, 10)
        self.status_subscription = self.create_subscription(
            String, '/robot/status', self.status_callback, 10)
        MESSAGES.labels(topic='/cmd_vel')
        MESSAGES.labels(topic='/robot/status')
        # TODO 2: inicializar métricas y estado de seguimiento.
        start_http_server(8000, addr='127.0.0.1')
        self.get_logger().info('Exporter listening on localhost:8000')

    def command_callback(self, msg):
        start = time.perf_counter()
        try:
            MESSAGES.labels(topic='/cmd_vel').inc()
            # TODO 3: instrumentar velocidad, timestamp, comandos inválidos y duración.
            LAST_MESSAGE_TIMESTAMP.set(time.time())

            linear = msg.linear.x
            angular = msg.angular.z
            if (not math.isfinite(linear)
                    or not math.isfinite(angular)
                    or abs(linear) > LINEAR_LIMIT
                    or abs(angular) > ANGULAR_LIMIT):
                INVALID_COMMANDS.inc()
                self.get_logger().warning('Invalid command observed')
                return

            LINEAR_VELOCITY.set(linear)
            ANGULAR_VELOCITY.set(angular)
        finally:
            # TODO 3: medir duración de procesamiento (no latencia extremo a extremo).
            CALLBACK_DURATION.observe(time.perf_counter() - start)

    def status_callback(self, msg):
        MESSAGES.labels(topic='/robot/status').inc()
        # TODO 4: validar JSON, actualizar batería y contabilizar errores.
        try:
            status = json.loads(msg.data)
        except (TypeError, ValueError):
            self.get_logger().warning('Malformed status JSON ignored')
            return
        if not isinstance(status, dict):
            self.get_logger().warning('Status payload is not an object')
            return

        battery = status.get('battery')
        if (isinstance(battery, (int, float))
                and not isinstance(battery, bool)
                and math.isfinite(battery)):
            BATTERY_PERCENT.set(float(battery))
        else:
            self.get_logger().debug('Status without a valid battery value')

        errors = status.get('errors')
        if (not isinstance(errors, int)
                or isinstance(errors, bool)
                or errors < 0):
            self.get_logger().debug('Status without a valid errors value')
            return

        # TODO 4: primera muestra fija la línea base; delta negativo = reinicio.
        if self.previous_errors is None:
            self.previous_errors = errors
            return

        delta = errors - self.previous_errors
        if delta < 0:
            delta = errors
        if delta > 0:
            ROBOT_ERRORS.inc(delta)
        self.previous_errors = errors


def main(args=None):
    rclpy.init(args=args)
    node = RobotMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
