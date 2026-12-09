#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT/docker-compose.ros.yml"

export UID
export GID="$(id -g)"
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"

compose() {
    docker compose -f "$COMPOSE_FILE" "$@"
}

case "${1:-}" in
    build)
        compose up -d --build
        compose exec ros2dev bash -lc \
            'source /opt/ros/jazzy/setup.bash && colcon build --symlink-install'
        ;;
    shell)
        compose up -d
        compose exec ros2dev bash -lc \
            'source /opt/ros/jazzy/setup.bash; if [ -f install/setup.bash ]; then source install/setup.bash; fi; exec bash'
        ;;
    up)
        compose up -d
        ;;
    down)
        compose down
        ;;
    *)
        echo "Uso: $0 {build|shell|up|down}" >&2
        exit 1
        ;;
esac
