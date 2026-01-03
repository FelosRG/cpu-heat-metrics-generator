async function refresh() {
  const updatedEl = document.getElementById("updated");

  try {
    const res = await fetch("/api/telemetry", { cache: "no-store" });
    const data = await res.json();

    document.getElementById("cycles_per_second").textContent =
      data.cycles_per_second ?? "—";
    document.getElementById("avg_ms_per_cycle").textContent =
      data.avg_ms_per_cycle ?? "—";
    document.getElementById("avg_ms_publish_to_mosquitto").textContent =
      data.avg_ms_publish_to_mosquitto ?? "—";
    document.getElementById("avg_ms_update_cpu").textContent =
      data.avg_ms_update_cpu ?? "—";
    document.getElementById("avg_publish_rate").textContent =
      data.avg_publish_rate ?? "-";
    
    updatedEl.textContent = "Updated: " + data.timestamp;
  } catch {
    updatedEl.textContent = "Updated: ERROR (check server/redis)";
  }
}

refresh();
setInterval(refresh, 1000);