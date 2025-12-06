# Terraform Variables for AGISIT Chat Application

# Required: GCP Project ID
project_id = "agisit-test-474216"

# GCP Region and Zone
region = "europe-west1"
zone   = "europe-west1-b"

# VM Configuration
master_machine_type = "n1-standard-2"     # 4 vCPUs, 8GB RAM
worker_machine_type = "n1-standard-2"     # 4 vCPUs, 8GB RAM
worker_count        = 7               # Number of worker nodes

# SSH Configuration
ssh_user            = "ubuntu"
ssh_public_key_path = "~/.ssh/id_rsa.pub"

# OS Image
os_image = "ubuntu-2004-focal-v20240830"