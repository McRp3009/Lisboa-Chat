terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  zone    = var.zone
  credentials = file("agisit-test-474216-0927742216c9.json")
}

#######################
# Network
#######################
 resource "google_compute_network" "k8s_network" {
   name                    = "k8s-network"
   auto_create_subnetworks = true
}

resource "google_compute_firewall" "k8s_firewall" {
  name    = "k8s-firewall"
  network = google_compute_network.k8s_network.name

  allow {
    protocol = "tcp"
    ports    = ["22", "80", "443", "6443", "2379-2380", "10250-10252", "10255", "30000-32767", "179", "5473" ]
  }

  allow {
    protocol = "udp"
    ports    = ["8285", "8472"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["k8s-node"]

  allow {
    protocol = "ipip" # For Calico networking
  }
}

#######################
# Master node
#######################
resource "google_compute_instance" "k8s_master" {
  name         = "k8s-master"
  machine_type = var.master_machine_type
  zone         = var.zone

  boot_disk {
    initialize_params {
      image = var.os_image
      size  = 20
    }
  }

  network_interface {
    network = google_compute_network.k8s_network.name
    access_config {}
  }

  metadata = {
    ssh-keys = "${var.ssh_user}:${file(var.ssh_public_key_path)}"
  }

  tags = ["k8s-node", "k8s-master"]

  service_account {
    scopes = ["cloud-platform"]
  }
}

#######################
# Worker nodes
#######################
resource "google_compute_instance" "k8s_workers" {
  count        = var.worker_count
  name         = "k8s-worker-${count.index + 1}"
  machine_type = var.worker_machine_type
  zone         = var.zone

  boot_disk {
    initialize_params {
      image = var.os_image
      size  = 20
    }
  }

  network_interface {
    network = google_compute_network.k8s_network.name
    access_config {}
  }

  metadata = {
    ssh-keys = "${var.ssh_user}:${file(var.ssh_public_key_path)}"
  }

  tags = ["k8s-node", "k8s-worker"]

  service_account {
    scopes = ["cloud-platform"]
  }
}
