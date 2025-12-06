#!/bin/bash
set -e

# -----------------------------
# 0️⃣ Ensure dependencies
# -----------------------------
for cmd in terraform ansible jq kubectl; do
  if ! command -v $cmd &>/dev/null; then
    echo "❌ $cmd is required but not installed. Aborting."
    exit 1
  fi
done

# -----------------------------
# Build and push images
# -----------------------------
echo "Building and pushing Docker images..."
./build_and_push_docker_images.sh

# -----------------------------
# 1️⃣ Initialize Terraform
# -----------------------------
echo "Initializing Terraform..."
cd ../terraform
terraform init

ssh-keygen -t rsa -b 2048

# -----------------------------
# 2️⃣ Apply Terraform resources
# -----------------------------
echo "Applying Terraform configuration..."
terraform apply -auto-approve

# -----------------------------
# 3️⃣ Fetch outputs
#-----------------------------
# Pega os IPs dos workers como array
readarray -t WORKER_IPS < <(terraform output -json worker_external_ips | jq -r '.[]')
MASTER_IP=$(terraform output -raw master_external_ip)

echo "✅ Master IP: $MASTER_IP"
echo "✅ Worker IPs: $WORKER_IPS"

# -----------------------------
# 5️⃣ Set up Ansible inventory dynamically
# -----------------------------
cd ../ansible

cat > inventory.ini <<EOF
master    ansible_host=${MASTER_IP} ansible_user=ubuntu ansible_connection=ssh ansible_ssh_common_args='-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null'
EOF

i=1
for ip in "${WORKER_IPS[@]}"; do
  echo "worker${i}    ansible_host=${ip} ansible_user=ubuntu ansible_connection=ssh ansible_ssh_common_args='-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null'" >> inventory.ini
  i=$((i+1))
done

cat >> inventory.ini <<EOF
#worker4          ansible_host=XX.XX.XX.XX ansible_user=ubuntu ansible_connection=ssh

# The local deployment host VM
[osmgmt]
localhost           ansible_connection=local

# Contains the web servers
[workers]
EOF

i=1
for ip in "${WORKER_IPS[@]}"; do
  echo "worker${i}" >> inventory.ini
  i=$((i+1))
done

cat >> inventory.ini <<EOF
#worker4

[targets]
master
EOF

i=1
for ip in "${WORKER_IPS[@]}"; do
  echo "worker${i}" >> inventory.ini
  i=$((i+1))
done


#--------------
# 6️⃣ Run Ansible playbook
# -----------------------------
echo "Running Ansible playbook to install Kubernetes and deploy services..."

sleep 30 # Wait a bit for the VMs to be fully ready

ansible-playbook -i inventory.ini ansible-all.yml

ansible-playbook -i inventory.ini ansible-gitlab-runner.yml

# -----------------------------
# 🎉 Done
# -----------------------------
echo "🎉 Deployment finished!"