#!/bin/bash
# GCN Database Backup Script
# Usage: ./backup.sh [daily|weekly|manual]

set -e

BACKUP_TYPE=${1:-manual}
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup/${BACKUP_TYPE}"
BACKUP_FILE="gcn_backup_${BACKUP_TYPE}_${TIMESTAMP}"

echo "Starting GCN database backup: ${BACKUP_TYPE}"

# Create backup directory
mkdir -p "${BACKUP_DIR}"

# MongoDB backup
echo "Backing up MongoDB..."
mongodump \
  --host mongodb \
  --username "${MONGO_ROOT_USERNAME:-gcnadmin}" \
  --password "${MONGO_ROOT_PASSWORD:-gcn_secure_password_2024}" \
  --db gcn_database \
  --out "${BACKUP_DIR}/${BACKUP_FILE}_mongo"

# Redis backup (RDB file)
echo "Backing up Redis..."
redis-cli -h redis -a "${REDIS_PASSWORD:-gcn_redis_password_2024}" SAVE

# Copy Redis dump
cp /data/redis/dump.rdb "${BACKUP_DIR}/${BACKUP_FILE}_redis.rdb"

# Typesense data backup
echo "Backing up Typesense..."
cp -r /data/typesense "${BACKUP_DIR}/${BACKUP_FILE}_typesense"

# Create compressed archive
echo "Compressing backup..."
tar -czf "${BACKUP_DIR}/${BACKUP_FILE}.tar.gz" \
  -C "${BACKUP_DIR}" \
  "${BACKUP_FILE}_mongo" \
  "${BACKUP_FILE}_redis.rdb" \
  "${BACKUP_FILE}_typesense"

# Cleanup uncompressed files
rm -rf "${BACKUP_DIR}/${BACKUP_FILE}_mongo"
rm -f "${BACKUP_DIR}/${BACKUP_FILE}_redis.rdb"
rm -rf "${BACKUP_DIR}/${BACKUP_FILE}_typesense"

# Cleanup old backups (keep last 30 daily, 12 weekly, 10 manual)
echo "Cleaning up old backups..."
find "${BACKUP_DIR}" -name "*.tar.gz" -mtime +30 -delete 2>/dev/null || true

if [ "${BACKUP_TYPE}" = "daily" ]; then
  # Keep only last 30 daily backups
  ls -t "${BACKUP_DIR}"/gcn_backup_daily_*.tar.gz 2>/dev/null | tail -n +31 | xargs rm -f 2>/dev/null || true
elif [ "${BACKUP_TYPE}" = "weekly" ]; then
  # Keep only last 12 weekly backups
  ls -t "${BACKUP_DIR}"/gcn_backup_weekly_*.tar.gz 2>/dev/null | tail -n +13 | xargs rm -f 2>/dev/null || true
fi

echo "Backup completed: ${BACKUP_DIR}/${BACKUP_FILE}.tar.gz"
echo "$(date): ${BACKUP_TYPE} backup completed - ${BACKUP_FILE}.tar.gz" >> /backup/backup.log