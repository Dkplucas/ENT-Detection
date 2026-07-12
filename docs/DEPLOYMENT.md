# Deployment Guide

## Prerequisites

- Docker & Docker Compose
- PostgreSQL (for production; SQLite for development)
- Nginx or reverse proxy
- SSL/TLS certificate
- SendGrid account with verified sender domain

## Quick Deployment with Docker Compose

### Development Environment

```bash
docker compose up --build
# Dashboard: http://localhost:3000
# API: http://localhost:8000
```

### Production Environment

Create `docker-compose.prod.yml`:

```yaml
version: '3.9'
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: ent_db
      POSTGRES_USER: ent_user
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: always
    networks:
      - internal

  backend:
    image: ent-backend:latest
    environment:
      DATABASE_URL: postgresql://ent_user:${DB_PASSWORD}@postgres:5432/ent_db
      REDDIT_TERMS: ear infection,hearing loss,tonsillitis
      YOUTUBE_SEARCH_TERMS: pediatric ear infection,child hearing loss
      YOUTUBE_API_KEY: ${YOUTUBE_API_KEY}
      SENDGRID_API_KEY: ${SENDGRID_API_KEY}
      SENDGRID_SENDER: alerts@yourdomain.com
      REPORT_RECIPIENTS: clinician1@yourdomain.com,clinician2@yourdomain.com
      API_KEY: ${API_KEY}
      ALLOWED_ORIGINS: https://yourdomain.com
      LOG_LEVEL: WARNING
      SCHEDULE_ENABLED: 'true'
    depends_on:
      - postgres
    restart: always
    networks:
      - internal
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    image: ent-frontend:latest
    environment:
      NEXT_PUBLIC_API_URL: https://yourdomain.com/api
    restart: always
    networks:
      - web

  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - backend
      - frontend
    restart: always
    networks:
      - web
      - internal

volumes:
  postgres_data:

networks:
  web:
  internal:
```

Create `nginx.conf`:

```nginx
upstream backend {
  server backend:8000;
}

upstream frontend {
  server frontend:3000;
}

server {
  listen 80;
  server_name yourdomain.com;
  return 301 https://$server_name$request_uri;
}

server {
  listen 443 ssl http2;
  server_name yourdomain.com;

  ssl_certificate /etc/nginx/ssl/cert.pem;
  ssl_certificate_key /etc/nginx/ssl/key.pem;
  ssl_protocols TLSv1.2 TLSv1.3;
  ssl_ciphers HIGH:!aNULL:!MD5;
  ssl_prefer_server_ciphers on;

  # Security headers
  add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-Frame-Options "DENY" always;
  add_header X-XSS-Protection "1; mode=block" always;

  # API routes
  location /api/ {
    proxy_pass http://backend/api/;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 86400;
  }

  # Frontend
  location / {
    proxy_pass http://frontend/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  }
}
```

Deploy:

```bash
# Set environment variables
export DB_PASSWORD=$(openssl rand -base64 32)
export API_KEY=$(openssl rand -base64 32)
export YOUTUBE_API_KEY="your-youtube-key"
export SENDGRID_API_KEY="your-sendgrid-key"

# Save to .env.production
cat > .env.production << EOF
DB_PASSWORD=$DB_PASSWORD
API_KEY=$API_KEY
YOUTUBE_API_KEY=$YOUTUBE_API_KEY
SENDGRID_API_KEY=$SENDGRID_API_KEY
EOF

# Deploy
docker compose -f docker-compose.prod.yml up -d
```

## Environment Variables

### Required (Production)

```bash
# Database (use PostgreSQL, not SQLite)
DATABASE_URL=postgresql://user:password@host:5432/dbname

# Email alerts
SENDGRID_API_KEY=sg_...
SENDGRID_SENDER=alerts@yourdomain.com
REPORT_RECIPIENTS=clinician@yourdomain.com

# API security
API_KEY=your-strong-random-key

# Frontend
NEXT_PUBLIC_API_URL=https://yourdomain.com/api
```

### Optional

```bash
# YouTube
YOUTUBE_API_KEY=...

# Logging
LOG_LEVEL=WARNING

# CORS
ALLOWED_ORIGINS=https://yourdomain.com
```

## Database Setup

### PostgreSQL

```bash
# Create database
createdb -U postgres ent_db
createuser ent_user -P
psql ent_db -c "GRANT ALL PRIVILEGES ON DATABASE ent_db TO ent_user;"

# Run migrations
export DATABASE_URL=postgresql://ent_user:password@localhost:5432/ent_db
alembic upgrade head
```

### Backup Strategy

```bash
# Daily backup
0 2 * * * pg_dump -U ent_user ent_db | gzip > /backups/ent_db_$(date +\%Y\%m\%d).sql.gz

# Restore
gunzip < /backups/ent_db_20260705.sql.gz | psql -U ent_user ent_db
```

## Monitoring & Logging

### Health Checks

```bash
# API health
curl https://yourdomain.com/

# Database connectivity
docker exec container_name curl http://localhost:8000/

# Logs
docker logs container_name -f

# Resource usage
docker stats
```

### Structured Logging

All logs are JSON formatted and sent to stdout:

```json
{
  "timestamp": "2026-07-05 20:30:00",
  "level": "ERROR",
  "logger": "app.services",
  "message": "Collection failed",
  "source": "reddit"
}
```

Send logs to cloud provider:
- AWS CloudWatch: `docker logs` driver
- Datadog: JSON logging integration
- ELK Stack: Elasticsearch + Logstash + Kibana

## Scaling Considerations

### Horizontal Scaling

Use load balancer in front of multiple backend instances:

```yaml
backend:
  deploy:
    replicas: 3
```

### Vertical Scaling

Increase resources for high-traffic:
- Database: Larger instance, connection pooling
- Backend: More memory for NLP models
- Frontend: CDN caching

### Caching

- Frontend: Cloudflare, AWS CloudFront
- API: Redis for session data
- Database: Connection pooling with pgBouncer

## Security Checklist

- [ ] HTTPS enabled (SSL/TLS certificate)
- [ ] Strong API key (32+ random characters)
- [ ] Database password strong and rotated
- [ ] CORS restricted to your domain
- [ ] SendGrid credentials secure
- [ ] Logs don't contain sensitive data
- [ ] Database backups encrypted
- [ ] Regular security updates applied
- [ ] Rate limiting enabled
- [ ] Access logs reviewed

## Troubleshooting

### Application Won't Start

```bash
# Check logs
docker logs container_name

# Check database connection
docker exec container_name curl http://localhost:8000/

# Check migrations
alembic current
alembic history
```

### High Memory Usage

- Increase Docker memory limit
- Reduce APScheduler job frequency
- Implement caching

### Slow Database Queries

```bash
# Enable query logging
SET log_statement = 'all';

# Check slow queries
SELECT * FROM pg_stat_statements ORDER BY total_time DESC;

# Add indexes
CREATE INDEX idx_item_source ON item(source);
CREATE INDEX idx_assessment_created ON assessment(created_at);
```

### Email Alerts Not Sending

```bash
# Test SendGrid
curl --request POST \
  --url https://api.sendgrid.com/v3/mail/send \
  --header 'authorization: Bearer SG.xxxxx' \
  --header 'content-type: application/json'

# Check API key
grep SENDGRID_API_KEY .env
```

## Maintenance

### Weekly
- Review error logs
- Monitor database size
- Check backup completion

### Monthly
- Update dependencies
- Rotate API keys
- Review access logs

### Quarterly
- Performance testing
- Security audit
- Disaster recovery drill

## Rollback Procedure

If deployment has issues:

```bash
# Rollback to previous version
git checkout HEAD~1
docker compose -f docker-compose.prod.yml up -d

# Or revert database migrations
alembic downgrade -1

# Restore from backup
gunzip < /backups/ent_db_20260704.sql.gz | psql ent_db
```
