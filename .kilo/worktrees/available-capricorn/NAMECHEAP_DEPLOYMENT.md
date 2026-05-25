# GCN Deployment to Namecheap - Complete Guide

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              NAMECHEAP VPS SERVER                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                        NGINX REVERSE PROXY                          │    │
│  │                     (Ports 80 HTTP, 443 HTTPS)                      │    │
│  └──────────────────────────────┬──────────────────────────────────────┘    │
│                                 │                                           │
│          ┌──────────────────────┼──────────────────────┐                    │
│          │                      │                      │                    │
│  ┌───────▼───────┐    ┌─────────▼─────────┐    ┌───────▼───────┐            │
│  │   FRONTEND    │    │     BACKEND       │    │   BACKEND     │            │
│  │   (React)     │    │   (FastAPI)       │    │   (WebSocket) │            │
│  │  Port 3000    │    │    Port 8001      │    │   Port 8002   │            │
│  └───────────────┘    └─────────┬─────────┘    └───────────────┘            │
│                                 │                                           │
│                ┌────────────────┼────────────────┐                          │
│                │                │                │                          │
│       ┌────────▼────────┐       │      ┌─────────▼─────────┐                │
│       │     MONGODB     │       │      │       REDIS       │                │
│       │   (Database)    │       │      │      (Cache)      │                │
│       │    Port 27017   │       │      │     Port 6379     │                │
│       └─────────────────┘       │      └───────────────────┘                │
│                                 │                                           │
│                  ┌──────────────┴───────────────────┐                       │
│                  │                                  │                       │
│         ┌────────▼──────────────────────────────────▼────┐                  │
│         │         DOCKER CONTAINER NETWORK               │                  │
│         │            (gcn-network bridge)                │                  │
│         └────────────────────────────────────────────────┘                  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
         │                                           │
         │            External Services              │
         ▼                                           ▼
┌─────────────────┐      ┌─────────────┐      ┌─────────────┐
│   Emergent AI   │      │   Stripe    │      │   Resend    │
│   (LLM API)     │      │ (Payments)  │      │  (Email)    │
└─────────────────┘      └─────────────┘      └─────────────┘
```

---

## IMPORTANT: Hosting Requirements

**This application requires Namecheap VPS (Virtual Private Server), NOT shared hosting.**

| Hosting Type | Docker Support | Can Deploy GCN? |
|--------------|----------------|-----------------|
| Shared Hosting | ❌ No | ❌ No |
| WordPress Hosting | ❌ No | ❌ No |
| VPS (Linux) | ✅ Yes | ✅ Yes |
| Dedicated Server | ✅ Yes | ✅ Yes |

### Note: The deployment guide specifies:
- Linux Distribution: Ubuntu
- Minimum Version: Ubuntu 22.04+

### Recommended Namecheap VPS Plans
- **Bootstrapped**: $29.88/year - 1 GB RAM, 1 CPU, 30 GB SSD
- **Pro**: $59.88/year - 2 GB RAM, 2 CPUs, 50 GB SSD  
- **Premium**: $119.88/year - 4 GB RAM, 4 CPUs, 100 GB SSD

---

## Part 1: Deploying Application to Namecheap VPS

### Prerequisites

1. **Namecheap VPS** with Ubuntu 22.04+ (recommended)
2. **Domain name** registered at Namecheap (point to VPS IP)
3. **SSH client** (Terminal on Mac/Linux or PuTTY on Windows)

### Step 1: Initial Server Setup

```bash
# 1. Connect to your VPS via SSH
ssh root@your-vps-ip-address

# 2. Update system packages
apt update && apt upgrade -y

# 3. Install required packages
apt install -y curl git wget nano docker.io docker-compose

# 4. Enable and start Docker
systemctl enable docker
systemctl start docker

# 5. Add docker group permissions (optional)
usermod -aG docker $USER
```

### Step 2: Configure Firewall

```bash
# Allow SSH (important!)
ufw allow 22/tcp

# Allow HTTP and HTTPS
ufw allow 80/tcp
ufw allow 443/tcp

# Enable firewall
ufw enable

# Check status
ufw status
```

### Step 3: Clone and Configure the Application

```bash
# 1. Navigate to home directory
cd /root

# 2. Clone the repository (replace with your repo URL)
git clone https://github.com/your-org/gcn.git
cd gcn

# 3. Create environment file
cat > .env << 'EOF'
# Security - Generate strong secrets
MONGO_ROOT_PASSWORD=your_secure_mongo_password_2024
MONGO_ROOT_USERNAME=gcnadmin
REDIS_PASSWORD=your_secure_redis_password_2024
JWT_SECRET=$(openssl rand -hex 64)

# Your domain (replace with your domain)
REACT_APP_BACKEND_URL=https://yourdomain.com
CORS_ORIGINS=https://yourdomain.com

# API Keys (get from respective services - leave blank if not using)
EMERGENT_LLM_KEY=
STRIPE_API_KEY=
RESEND_API_KEY=
SENDER_EMAIL=noreply@yourdomain.com

# Ports
HTTP_PORT=80
HTTPS_PORT=443
EOF

# 4. Generate JWT_SECRET properly
JWT_SECRET=$(openssl rand -hex 64)
sed -i "s/JWT_SECRET=.*/JWT_SECRET=$JWT_SECRET/" .env
```

### Step 4: Build and Start Docker Containers

```bash
# 1. Navigate to project directory
cd /root/gcn

# 2. Build and start all services
docker-compose up -d --build

# 3. Check status
docker-compose ps

# 4. View logs
docker-compose logs -f
```

### Step 5: Domain Configuration

```bash
# 1. Update domain DNS records in Namecheap dashboard:
#    - Login to Namecheap
#    - Go to Domain List > Manage > DNS
#    - Add A Record: @ -> your-vps-ip-address
#    - Add A Record: www -> your-vps-ip-address

# 2. Wait for DNS propagation (up to 24 hours, usually minutes)
```

### Step 6: SSL/HTTPS Setup

```bash
# 1. Install Certbot
apt install -y certbot python3-certbot-nginx

# 2. Stop nginx temporarily
docker-compose stop nginx

# 3. Stop any service on port 80
systemctl stop nginx

# 4. Get Let's Encrypt certificate
certbot certonly --standalone -d yourdomain.com -d www.yourdomain.com

# 5. Copy certificates to nginx directory
mkdir -p nginx/ssl
cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/

# 6. Enable SSL configuration
cp nginx/conf.d/ssl.conf.example nginx/conf.d/ssl.conf
nano nginx/conf.d/ssl.conf  # Update domain name

# 7. Restart nginx
docker-compose up -d nginx

# 8. Setup auto-renewal
certbot renew --dry-run
```

---

## Part 2: Database Deployment (MongoDB)

The MongoDB database is included in the Docker Compose setup. Here's how to manage it:

### MongoDB Container Setup

MongoDB runs automatically in the Docker Compose stack:

```yaml
# From docker-compose.yml
mongodb:
  image: mongo:7.0
  container_name: gcn-mongodb
  environment:
    MONGO_INITDB_ROOT_USERNAME: gcnadmin
    MONGO_INITDB_ROOT_PASSWORD: ${MONGO_ROOT_PASSWORD}
    MONGO_INITDB_DATABASE: gcn_database
  volumes:
    - mongodb_data:/data/db
```

### Database Backup

```bash
# 1. Create backup directory
mkdir -p /root/gcn/backups

# 2. Run MongoDB backup
docker-compose exec mongodb mongodump \
  --authenticationDatabase admin \
  -u gcnadmin -p YOUR_MONGO_PASSWORD \
  --out /data/backup/$(date +%Y%m%d)

# 3. Copy backup to host
docker cp gcn-mongodb:/data/backup/$(date +%Y%m%d) /root/gcn/backups/

# 4. List backups
ls -la /root/gcn/backups/
```

### Database Restore

```bash
# 1. Copy backup to container
docker cp /root/gcn/backups/20240101 gcn-mongodb:/data/restore/

# 2. Restore from backup
docker-compose exec mongodb mongorestore \
  --authenticationDatabase admin \
  -u gcnadmin -p YOUR_MONGO_PASSWORD \
  /data/restore/20240101
```

### Database Connection String

Your application connects to MongoDB using:
```
mongodb://gcnadmin:PASSWORD@mongodb:27017/gcn_database
```

---

## Part 3: Redis Deployment

Redis is included in Docker Compose and runs automatically:

```yaml
redis:
  image: redis:7-alpine
  container_name: gcn-redis
  command: redis-server --appendonly yes --requirepass ${REDIS_PASSWORD}
  volumes:
    - redis_data:/data
```

### Redis Management

```bash
# Access Redis CLI
docker-compose exec redis redis-cli -a YOUR_REDIS_PASSWORD

# Common commands:
# KEYS *        - List all keys
# GET keyname   - Get value
# FLUSHALL     - Clear all data (careful!)
```

---

## Part 4: Troubleshooting

### Container Won't Start

```bash
# Check logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f mongodb

# Common fixes:
# - Wait for MongoDB healthcheck (40s on first start)
# - Check .env file has all required variables
# - Check ports are not in use: netstat -tulpn
```

### Database Connection Issues

```bash
# Test MongoDB connection
docker-compose exec mongodb mongosh -u gcnadmin -p YOUR_PASSWORD

# Check MongoDB logs
docker-compose logs mongodb
```

### SSL Certificate Issues

```bash
# Check certificate dates
certbot certificates

# Manual renewal
certbot renew --force-renewal

# Check nginx SSL config
docker-compose exec nginx nginx -t
```

### WebSocket Issues

```bash
# Check WebSocket proxy settings in nginx.conf
# Ensure Upgrade and Connection headers are set
grep -A 10 "proxy_http_version" nginx/nginx.conf
```

---

## Part 5: Maintenance Commands

### View All Logs

```bash
docker-compose logs -f
```

### Restart Services

```bash
docker-compose restart
```

### Update Application

```bash
git pull
docker-compose up -d --build
docker image prune -f
```

### Stop Application

```bash
docker-compose down
```

### Complete Uninstall

```bash
docker-compose down -v
docker system prune -a
```

---

## Quick Reference Card

| Task | Command |
|------|---------|
| Start | `docker-compose up -d` |
| Stop | `docker-compose down` |
| Logs | `docker-compose logs -f` |
| Restart | `docker-compose restart` |
| Update | `git pull && docker-compose up -d --build` |
| Backup DB | `docker-compose exec mongodb mongodump ...` |
| SSL Renew | `certbot renew` |

---

**GCN - Global Council of Nations**
*Deployed to Namecheap VPS*