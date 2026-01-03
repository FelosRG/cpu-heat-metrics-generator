const API_URL = "http://localhost:8000/api";

const slider_sleep_time = document.getElementById("sleep_time_slider");
const slider_publish_interval = document.getElementById("publish_slider");
const sleep_time_element = document.getElementById("sleep_time_value");
const publish_interval_element = document.getElementById("publish_interval");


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
    document.getElementById("cpu_usage").textContent =
      data.cpu_usage ?? "-";
    document.getElementById("mem_usage_mb").textContent =
      data.mem_usage_mb ?? "-";
    
    updatedEl.textContent = "Updated: " + data.timestamp;
  } catch {
    updatedEl.textContent = "Updated: ERROR (check HTML/JS)";
  }
}

function getCurrentSliderValues() {
  return {
    sleep_time_per_cycle_ms: Number(slider_sleep_time.value),
    publish_metrics_every_cycle: Number(slider_publish_interval.value),
  }
};

async function postSlideValues(values){
  try {
    const res = await fetch(API_URL + '/update_parameters', {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });

    if (!res.ok){
      const text = await res.text();
      console.error("POST failed:", res.status, text);
      return;
    } else {
      console.log(res.body);
    }
  } catch (err) {
      console.error("Network error: ", err);
  }
};

// Debounce helper: waits until user pauses movement
function debounce(fn, delay = 250) {
  let t;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), delay);
  };
}

const debouncedSend = debounce(async () => {
  const values = getCurrentSliderValues();
  await postSlideValues(values);
}, 250);

function handleSliderInput() {
  // Update the UI text
  sleep_time_element.textContent = slider_sleep_time.value;
  publish_interval_element.textContent = slider_publish_interval.value;
  // Send to backend (debounced)
  debouncedSend();
}

// Update telemetry values in the UI
refresh();
setInterval(refresh, 1000);

// Fire on drag movement (live)
slider_publish_interval.addEventListener("input", handleSliderInput);
slider_sleep_time.addEventListener("input", handleSliderInput);

// Also send once at the end of dragging (mouse/touch release)
slider_publish_interval.addEventListener("change", async () => postSlideValues(getCurrentSliderValues()));
slider_sleep_time.addEventListener("change", async () => postSlideValues(getCurrentSliderValues()));