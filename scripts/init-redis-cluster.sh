#!/usr/bin/env bash
# Init script to create a Redis Cluster from the multi-container compose.
# Run after `docker-compose -f docker-compose.redis-cluster.yml up -d`.

set -euo pipefail

COMPOSE_FILE="docker-compose.redis-cluster.yml"
NODES=(redis-node-0:6379 redis-node-1:6379 redis-node-2:6379 redis-node-3:6379 redis-node-4:6379 redis-node-5:6379)

echo "Waiting for redis nodes to be ready..."
for n in "${NODES[@]}"; do
  host=${n%%:*}
  port=${n##*:}
  echo -n "Checking $host:$port ... "
  tries=0
  until docker exec -i ${host} redis-cli -p ${port} PING >/dev/null 2>&1; do
    tries=$((tries+1))
    if [ $tries -gt 30 ]; then
      echo "\nERROR: $host not responding after $tries tries"
      exit 1
    fi
    sleep 1
  done
  echo "ok"
done

echo "Creating cluster..."
CMD=(docker exec -i redis-node-0 redis-cli --cluster create)
for n in "${NODES[@]}"; do
  CMD+=($n)
done
CMD+=(--cluster-replicas 1 --cluster-yes)

echo "Running: ${CMD[*]}"
"${CMD[@]}"

echo "Cluster created. Run 'docker exec -it redis-node-0 redis-cli -p 6379 CLUSTER NODES' to inspect."
