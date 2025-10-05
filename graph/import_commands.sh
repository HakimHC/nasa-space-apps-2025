#!/usr/bin/env bash
set -euo pipefail

# Stop any running service so we can safely import offline
docker compose down || true

# Remove any existing database so the bulk import can write a fresh one.
# (This is safe because we're about to re-import from CSV.)
rm -rf data/databases/neo4j data/transactions/neo4j || true

# Bulk import into the mounted ./data volume.
# NOTE the `--` before the database name to stop option parsing so 'neo4j'
# is not interpreted as another relationships file.
docker compose run --rm --user=neo4j neo4j bash -lc '
  /var/lib/neo4j/bin/neo4j-admin database import full \
    --overwrite-destination=true \
    --skip-bad-relationships=true \
    --bad-tolerance=1000000 \
    --skip-bad-entries-logging=true \
    --report-file=/import/import.report \
    --nodes=/import/nodes.csv \
    --relationships=/import/relationships.csv \
    -- \
    neo4j
'

echo "Import complete. Starting Neo4j..."
docker compose up -d

# Wait for Neo4j to come up so we can register/start the database if needed.
echo "Waiting for Neo4j to accept connections on bolt://localhost:7687 ..."
for i in {1..60}; do
  if docker compose exec -T neo4j cypher-shell -u neo4j -p neo4j_password -d system "RETURN 1" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

# In Neo4j 5, after an offline import you may need to register/start the DB in the system catalog.
docker compose exec -T neo4j cypher-shell -u neo4j -p neo4j_password -d system "CREATE DATABASE neo4j IF NOT EXISTS;"
docker compose exec -T neo4j cypher-shell -u neo4j -p neo4j_password -d system "START DATABASE neo4j;"

echo "✅ Neo4j is ready at http://localhost:7474"
echo "   Username: neo4j"
echo "   Password: neo4j_password"
