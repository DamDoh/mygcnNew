# GCN (Global Council of Nations) - Self-Hosted Deployment Guide

## Overview

This guide walks you through deploying GCN on your own server using Docker. The deployment includes:
- **MongoDB** - Database
- **Redis** - Caching and session management
- **FastAPI Backend** - API server
- **React Frontend** - Web application
- **Nginx** - Reverse proxy with SSL support

## Prerequisites

- A Linux server (Ubuntu 22.04+ recommended)
- Docker Engine 24.0+
- Docker Compose v2.20+
- A domain name pointing to your server
- SSL certificates (Let's Encrypt recommended)
- At least 2GB RAM, 2 CPU cores, 20GB storage

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/gcn.git
cd gcn
```

### 2. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit with your settings
nano .env
```

**Required settings:**
```env
# Security - Generate strong secrets
MONGO_ROOT_PASSWORD=your_secure_mongo_password
REDIS_PASSWORD=your_secure_redis_password
JWT_SECRET=$(openssl rand -hex 64)

# Your domain
REACT_APP_BACKEND_URL=https://yourdomain.com
CORS_ORIGINS=https://yourdomain.com

# API Keys (get from respective services)
EMERGENT_LLM_KEY=your_emergent_llm_key
STRIPE_API_KEY=sk_live_your_stripe_key
RESEND_API_KEY=re_your_resend_api_key
SENDER_EMAIL=noreply@yourdomain.com
```

### 3. Start the Application

```bash
# Build and start all services
docker-compose up -d --build

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Access Your Application

- **Web App**: http://yourdomain.com
- **API Health**: http://yourdomain.com/api/health

---

## SSL/HTTPS Setup (Let's Encrypt)

### Option A: Using Certbot (Recommended)

```bash
# Install Certbot
sudo apt update
sudo apt install certbot

# Stop nginx temporarily
docker-compose stop nginx

# Get certificates
sudo certbot certonly --standalone -d yourdomain.com -d www.yourdomain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/

# Enable SSL config
mv nginx/conf.d/ssl.conf.example nginx/conf.d/ssl.conf
# Edit ssl.conf and uncomment the server blocks, update domain name

# Restart nginx
docker-compose up -d nginx
```

### Option B: Using a Load Balancer

If you're behind a cloud load balancer (AWS ALB, Cloudflare, etc.), configure SSL termination there and keep the default HTTP configuration.

---

## Production Checklist

### Security
- [ ] Strong passwords for MongoDB and Redis
- [ ] Unique JWT_SECRET (64+ characters)
- [ ] SSL/HTTPS enabled
- [ ] Firewall configured (only ports 80, 443 exposed)
- [ ] Regular security updates

### Performance
- [ ] Adequate server resources (4GB+ RAM recommended for production)
- [ ] Redis configured for caching
- [ ] Gzip compression enabled (default)
- [ ] CDN for static assets (optional)

### Monitoring
- [ ] Health checks configured
- [ ] Log aggregation set up
- [ ] Uptime monitoring
- [ ] Error alerting

### Backup
- [ ] MongoDB backup schedule
- [ ] Backup verification process
- [ ] Disaster recovery plan

---

## Maintenance Commands

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f mongodb
```

### Restart Services
```bash
# All services
docker-compose restart

# Specific service
docker-compose restart backend
```

### Update Application
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up -d --build

# Clean up old images
docker image prune -f
```

### Database Backup
```bash
# Create backup
docker-compose exec mongodb mongodump --authenticationDatabase admin \
  -u gcnadmin -p YOUR_MONGO_PASSWORD \
  --out /data/backup/$(date +%Y%m%d)

# Copy backup from container
docker cp gcn-mongodb:/data/backup ./backups/
```

### Database Restore
```bash
# Copy backup to container
docker cp ./backups/20240101 gcn-mongodb:/data/restore/

# Restore
docker-compose exec mongodb mongorestore --authenticationDatabase admin \
  -u gcnadmin -p YOUR_MONGO_PASSWORD \
  /data/restore/20240101
```

---

## Scaling

### Horizontal Scaling
For high-traffic deployments, consider:
1. Running multiple backend instances behind a load balancer
2. Using MongoDB Atlas or a managed database
3. Using Redis Cluster
4. Deploying with Kubernetes

### Vertical Scaling
Increase container resources in `docker-compose.yml`:
```yaml
backend:
  deploy:
    resources:
      limits:
        cpus: '2'
        memory: 4G
      reservations:
        cpus: '1'
        memory: 2G
```

---

## Troubleshooting

### Backend won't start
```bash
# Check logs
docker-compose logs backend

# Common issues:
# - MongoDB not ready: Wait for healthcheck
# - Missing environment variables: Check .env file
# - Port conflict: Check if 8001 is in use
```

### Frontend build fails
```bash
# Check logs
docker-compose logs frontend

# Common issues:
# - Node memory: Add --max-old-space-size=4096
# - Missing REACT_APP_BACKEND_URL: Check .env
```

### Database connection issues
```bash
# Check MongoDB logs
docker-compose logs mongodb

# Test connection
docker-compose exec mongodb mongosh -u gcnadmin -p YOUR_PASSWORD
```

### WebSocket not connecting
- Ensure nginx is configured for WebSocket upgrade
- Check firewall allows WebSocket connections
- Verify SSL is properly configured

---

## Support

For issues and feature requests, please open an issue on the GitHub repository.

---

## Architecture

```
                    ┌─────────────────────┐
                    │    Load Balancer    │
                    │   (SSL Termination) │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │       Nginx         │
                    │   (Reverse Proxy)   │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
    ┌─────────▼─────────┐     │      ┌─────────▼─────────┐
    │     Frontend      │     │      │     Backend       │
    │  (React + Nginx)  │     │      │    (FastAPI)      │
    └───────────────────┘     │      └─────────┬─────────┘
                              │                │
                    ┌─────────▼─────────┐     │
                    │   WebSocket API   │     │
                    └───────────────────┘     │
                                              │
              ┌───────────────────────────────┼───────────────┐
              │                               │               │
    ┌─────────▼─────────┐          ┌─────────▼─────────┐     │
    │      MongoDB      │          │       Redis       │     │
    │    (Database)     │          │     (Cache)       │     │
    └───────────────────┘          └───────────────────┘     │
                                                              │
                                              ┌───────────────▼───────────────┐
                                              │      External Services        │
                                              │  (OpenAI, Stripe, Resend)     │
                                              └───────────────────────────────┘
```

---

**GCN - Global Council of Nations**
*Empowering Global Leaders to Create Impact*
