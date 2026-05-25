# TLS Configuration for MongoDB and Redis
# Copy to the appropriate location and update your connection strings.
#
# MongoDB with TLS:
#   MONGO_URL="mongodb://gcnadmin:<PASSWORD>@gcn-mongodb:27017/?tls=true&tlsCAFile=/etc/ssl/certs/ca.pem"
#
# Redis with TLS:
#   REDIS_URL="rediss://:<PASSWORD>@gcn-redis:6379"

# --- MongoDB TLS Setup ---
# 1. Generate CA and server certificates:
#    openssl req -x509 -newkey rsa:4096 -keyout mongodb-key.pem -out mongodb-cert.pem -days 365 -nodes -subj "/CN=gcn-mongodb"
#    cat mongodb-key.pem mongodb-cert.pem > mongodb.pem
#
# 2. In mongod.conf:
#    net:
#      tls:
#        mode: requireTLS
#        certificateKeyFile: /etc/mongodb/mongodb.pem
#        CAFile: /etc/mongodb/mongodb.pem
#
# 3. Update docker-compose.yml backend environment:
#    MONGO_URL: "mongodb://gcnadmin:${MONGO_ROOT_PASSWORD}@gcn-mongodb:27017/gcn_database?tls=true&tlsAllowInvalidCertificates=true"

# --- Redis TLS Setup ---
# 1. Generate certificates:
#    openssl req -x509 -newkey rsa:4096 -keyout redis-key.pem -out redis-cert.pem -days 365 -nodes -subj "/CN=gcn-redis"
#
# 2. In redis.conf:
#    port 0
#    tls-port 6379
#    tls-cert-file /etc/redis/redis-cert.pem
#    tls-key-file /etc/redis/redis-key.pem
#    tls-ca-cert-file /etc/redis/redis-cert.pem
#
# 3. Update docker-compose.yml backend environment:
#    REDIS_URL: "rediss://:${REDIS_PASSWORD}@gcn-redis:6379"