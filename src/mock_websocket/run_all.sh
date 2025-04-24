#!/usr/bin/env bash

# Valores por defecto
SERVER_URL="localhost"
SERVER_PORT=8767
BROADCAST_URL="localhost"
BROADCAST_PORT=8765
VENV_PATH="./venv"  # Valor por defecto para el entorno virtual


# Leer los argumentos de la línea de comandos
while getopts "u:p:c:k:v:" opt; do
  case ${opt} in
    u)
      SERVER_URL=${OPTARG}
      ;;
    p)
      SERVER_PORT=${OPTARG}
      ;;
    c)
      BROADCAST_URL=${OPTARG}
      ;;
    k)
      BROADCAST_PORT=${OPTARG}
      ;;
    v)
      VENV_PATH=${OPTARG}
      ;;
    *)
      echo "Usage: $0 [-u server_url] [-p server_port] [-c broadcast_url] [-k broadcast_port] [-v venv_path]"
      exit 1
      ;;
  esac
done

# Imprimir los valores para ver si se pasaron correctamente
echo "Server URL: $SERVER_URL"
echo "Server Port: $SERVER_PORT"
echo "Broadcast URL: $BROADCAST_URL"
echo "Broadcast Port: $BROADCAST_PORT"
echo "Virtual Environment: $VENV_PATH"

# Verificar si el entorno virtual existe
if [ ! -d "$VENV_PATH" ]; then
  echo "Error: El entorno virtual '$VENV_PATH' no existe."
  exit 1
fi

# Activamos el entorno virtual
source "$VENV_PATH/bin/activate"

# Abrimos nuevas ventanas de terminal y ejecutamos los scripts con los parámetros proporcionados
gnome-terminal -- bash -c "source $VENV_PATH/bin/activate && python3 websocket_mock.py --url $SERVER_URL --port $SERVER_PORT; exec bash"
echo "python3 broadcaster.py --server_url $BROADCAST_URL --server_port $BROADCAST_PORT --to_connect_url $SERVER_URL --to_connect_port $SERVER_PORT"
gnome-terminal -- bash -c "source $VENV_PATH/bin/activate && python3 broadcaster.py --server_url $BROADCAST_URL --server_port $BROADCAST_PORT --to_connect_url $SERVER_URL --to_connect_port $SERVER_PORT; exec bash"
gnome-terminal -- bash -c "source $VENV_PATH/bin/activate && python3 websocket_client.py --url $BROADCAST_URL --port $BROADCAST_PORT; exec bash"
