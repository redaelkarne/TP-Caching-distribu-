<#
PowerShell init script to create a Redis Cluster after starting the docker-compose file.
Run from project root (PowerShell):

    docker-compose -f docker-compose.redis-cluster.yml up -d
    .\scripts\init-redis-cluster.ps1

#>
param()

Write-Host "Waiting for redis nodes to be ready..."
$nodes = "redis-node-0:6379","redis-node-1:6379","redis-node-2:6379","redis-node-3:6379","redis-node-4:6379","redis-node-5:6379"
foreach ($n in $nodes) {
    $parts = $n -split ':'
    $host = $parts[0]
    $port = $parts[1]
    Write-Host -NoNewline "Checking $host:$port ... "
    $tries = 0
    while ($true) {
        try {
            docker exec -i $host redis-cli -p $port PING | Out-Null
            break
        } catch {
            Start-Sleep -Seconds 1
            $tries++
            if ($tries -gt 30) {
                Write-Error "$host not responding after $tries tries"
                exit 1
            }
        }
    }
    Write-Host "ok"
}

Write-Host "Creating cluster..."
$args = $nodes + "--cluster-replicas","1","--cluster-yes"
docker exec -i redis-node-0 redis-cli --cluster create $args

Write-Host "Cluster created. Inspect with: docker exec -it redis-node-0 redis-cli -p 6379 CLUSTER NODES"
