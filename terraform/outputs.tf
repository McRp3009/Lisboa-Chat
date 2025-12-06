output "master_external_ip" {
  description = "External IP of the master node"
  value       = google_compute_instance.k8s_master.network_interface[0].access_config[0].nat_ip
}

output "worker_external_ips" {
  description = "External IPs of worker nodes"
  value       = [for worker in google_compute_instance.k8s_workers : worker.network_interface[0].access_config[0].nat_ip]
}

output "all_external_ips" {
  description = "All external IPs for easy copy-paste"
  value = {
    master  = google_compute_instance.k8s_master.network_interface[0].access_config[0].nat_ip
    workers = [for worker in google_compute_instance.k8s_workers : worker.network_interface[0].access_config[0].nat_ip]
  }
}