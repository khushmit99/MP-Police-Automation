# Deployment Guide

## Production Deployment

### Pre-Deployment Checklist

- [ ] All dependencies installed and tested
- [ ] Playwright browsers installed
- [ ] Directory permissions configured
- [ ] Logging configured
- [ ] Backup of configuration files
- [ ] Test run with sample FIRs
- [ ] Resource requirements met

### System Requirements

#### Minimum

- **CPU**: 2 cores
- **RAM**: 2 GB
- **Storage**: 10 GB (for PDFs and reports)
- **Network**: 10 Mbps minimum
- **Python**: 3.8+

#### Recommended

- **CPU**: 4 cores
- **RAM**: 4 GB
- **Storage**: 50 GB
- **Network**: 50 Mbps
- **Python**: 3.10+

### Installation Steps

#### 1. Linux/Ubuntu Server

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3.10 python3.10-venv python3-pip git -y

# Clone or download project
cd /app
git clone <repo-url> fir_system
cd fir_system

# Create virtual environment
python3.10 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright
python -m playwright install

# Create directories
mkdir -p /var/log/fir_system
mkdir -p /data/fir_reports
mkdir -p /tmp/fir_pdfs

# Set permissions
chmod 755 /var/log/fir_system
chmod 755 /data/fir_reports
chmod 755 /tmp/fir_pdfs
```

#### 2. Docker Deployment

**Dockerfile**:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy project
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright
RUN python -m playwright install

# Create directories
RUN mkdir -p /tmp/fir_pdfs /data/reports

# Run
ENTRYPOINT ["python", "main.py"]
```

**Build and Run**:

```bash
docker build -t fir-system:1.0 .
docker run -v /data/reports:/app/output fir-system:1.0
```

#### 3. Windows Server

```powershell
# Install Python (if not installed)
# From: https://www.python.org/downloads/

# Create project directory
New-Item -ItemType Directory -Path "C:\FIRSystem"
Set-Location "C:\FIRSystem"

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
python -m playwright install

# Create directories
New-Item -ItemType Directory -Path "C:\Data\FIRReports"
```

### Configuration for Production

**Edit `config.py`**:

```python
# Logging
LOG_LEVEL = "WARNING"  # Less verbose
LOG_FILE = Path("/var/log/fir_system/fir_processing.log")

# Directories
TEMP_PDFS_DIR = Path("/tmp/fir_pdfs")
OUTPUT_DIR = Path("/data/fir_reports")

# Timeouts - increase for slow networks
PLAYWRIGHT_TIMEOUT = 120000
PAGE_LOAD_TIMEOUT = 60000
MAX_PDF_WAIT_TIME = 45000

# Batch processing
BATCH_SIZE = 5
CLEANUP_TEMP_FILES = True

# Security
REQUIRED_KEYWORDS = [
    "FIR",
    "Police",
    "thana",
    "Date",
]
```

### Monitoring Setup

#### Log Monitoring

```bash
# Watch logs in real-time
tail -f /var/log/fir_system/fir_processing.log

# Check for errors
grep ERROR /var/log/fir_system/fir_processing.log

# Check status
tail -10 /var/log/fir_system/fir_processing.log
```

#### Report Generation Monitoring

```bash
# Monitor output directory
watch -n 5 "ls -lh /data/fir_reports/"

# Check file creation
stat /data/fir_reports/FIR_Master_Report.xlsx
```

### Automated Scheduling

#### Using Cron (Linux)

```bash
# Edit crontab
crontab -e

# Add scheduling (example: daily at 2 AM)
0 2 * * * /app/fir_system/run_scheduled.sh >> /var/log/fir_system/cron.log 2>&1
```

**Create `run_scheduled.sh`**:

```bash
#!/bin/bash
cd /app/fir_system
source .venv/bin/activate
echo "FIR links from database..." | python main.py
```

#### Using Task Scheduler (Windows)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (daily/weekly)
4. Add action: Run `run.bat`
5. Configure logging

### Health Checks

#### Basic Health Check Script

**`health_check.sh`**:

```bash
#!/bin/bash

echo "FIR System Health Check"
echo "======================="

# Check Python
python --version && echo "✓ Python OK" || echo "✗ Python FAILED"

# Check dependencies
python -c "import playwright, pdfplumber, pandas, openpyxl" && echo "✓ Dependencies OK" || echo "✗ Dependencies FAILED"

# Check directories
[ -d "/data/fir_reports" ] && echo "✓ Output dir OK" || echo "✗ Output dir FAILED"

# Check recent files
[ -f "/data/fir_reports/FIR_Master_Report.xlsx" ] && echo "✓ Recent report found" || echo "✗ No recent report"

# Check logs
[ -f "/var/log/fir_system/fir_processing.log" ] && echo "✓ Logs OK" || echo "✗ Logs FAILED"

echo "======================="
```

### Backup Strategy

#### Daily Backup

```bash
#!/bin/bash
# Backup reports
tar -czf /backups/fir_reports_$(date +%Y%m%d).tar.gz /data/fir_reports/

# Backup logs
tar -czf /backups/fir_logs_$(date +%Y%m%d).tar.gz /var/log/fir_system/

# Keep only last 30 days
find /backups -name "fir_*.tar.gz" -mtime +30 -delete
```

### Performance Tuning

#### For High Load

```python
# config.py
BATCH_SIZE = 10          # Increase concurrent processing
PLAYWRIGHT_TIMEOUT = 60000
CLEANUP_TEMP_FILES = True  # Free up disk space
```

#### For Low Resource Systems

```python
# config.py
BATCH_SIZE = 1           # Process one at a time
PLAYWRIGHT_TIMEOUT = 120000  # Allow longer timeouts
LOG_LEVEL = "WARNING"    # Reduce logging overhead
```

### Security Hardening

#### File Permissions

```bash
# Restrict output directory
chmod 750 /data/fir_reports
chown fir_user:fir_group /data/fir_reports

# Restrict logs
chmod 640 /var/log/fir_system/*
chown fir_user:fir_group /var/log/fir_system/

# Restrict temp files
chmod 700 /tmp/fir_pdfs
```

#### Process User

```bash
# Create dedicated user
sudo useradd -r -s /bin/false fir_user

# Run with limited privileges
sudo -u fir_user python main.py
```

#### Network Security

```bash
# Firewall (if accepting API requests)
sudo ufw allow 8000/tcp  # If using API
sudo ufw enable

# SSL/TLS (for API deployment)
# Use reverse proxy (nginx/Apache) with SSL
```

### Disaster Recovery

#### Backup Procedure

```bash
# Full system backup
tar -czf fir_system_backup_$(date +%Y%m%d_%H%M%S).tar.gz \
  --exclude=.venv \
  --exclude=temp_pdfs \
  --exclude=__pycache__ \
  /app/fir_system/
```

#### Restore Procedure

```bash
# Extract backup
tar -xzf fir_system_backup_20260518_120000.tar.gz -C /

# Reinstall dependencies
cd /app/fir_system
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install
```

### Upgrade Procedure

#### Before Upgrade

```bash
# Backup current installation
cp -r /app/fir_system /app/fir_system_backup_$(date +%Y%m%d)

# Test with sample
python main.py < sample_links.txt
```

#### Upgrade Steps

```bash
# Download new version
cd /app/fir_system
git pull origin main

# Update dependencies (if needed)
pip install --upgrade -r requirements.txt

# Test
python main.py --test

# Restart services
systemctl restart fir_system
```

### Troubleshooting Deployment

#### Issue: Permission Denied

**Solution**:

```bash
chmod +x /app/fir_system/main.py
chown fir_user:fir_group /app/fir_system/ -R
```

#### Issue: Port Already in Use (if API)

**Solution**:

```bash
lsof -i :8000
kill -9 <PID>
```

#### Issue: Out of Disk Space

**Solution**:

```bash
# Check usage
du -sh /data/fir_reports/
du -sh /tmp/fir_pdfs/

# Clean up old reports
find /data/fir_reports -mtime +90 -delete
```

#### Issue: Memory Issues

**Solution**:

```python
# config.py
BATCH_SIZE = 1  # Process one at a time
```

---

## Post-Deployment

### Validation

- [ ] System processes FIRs correctly
- [ ] Excel reports generated successfully
- [ ] Logs created and rotating
- [ ] Monitoring active
- [ ] Backups working
- [ ] Performance acceptable

### Documentation

- Update deployment notes
- Document custom configurations
- Create runbooks for operators
- Record contact information
- Document backup/restore procedures

### Support

- Setup alerting for errors
- Create troubleshooting guide
- Document common issues
- Setup escalation procedure

---

**Version**: 1.0
**Last Updated**: 2026-05-18
