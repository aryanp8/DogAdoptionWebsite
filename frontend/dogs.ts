interface NearbyShelter {
  id: number;
  name: string;
  distance_km: number;
}

const nearMe = document.getElementById("near-me") as HTMLButtonElement | null;

function showDistances(shelters: NearbyShelter[]): void {
  shelters.forEach((shelter, i) => {
    const info = document.querySelector(`[data-shelter="${shelter.id}"]`);
    if (!info) {
      return;
    }
    const label = info.querySelector(".shelter-distance") as HTMLElement;
    label.textContent = `${shelter.distance_km} km from you` + (i === 0 ? " (closest)" : "");
    label.hidden = false;

    const block = info.parentElement as HTMLElement;
    block.style.order = String(i);
  });
}

if (nearMe) {
  nearMe.style.order = "99";
  nearMe.addEventListener("click", () => {
    if (!navigator.geolocation) {
      nearMe.textContent = "Location is not supported in this browser";
      return;
    }
    nearMe.textContent = "Finding you...";
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const { latitude, longitude } = position.coords;
        const url = `${nearMe.dataset.url}?lat=${latitude}&lng=${longitude}`;
        const response = await fetch(url);
        const data = await response.json();
        showDistances(data.shelters);
        nearMe.hidden = true;
      },
      () => {
        nearMe.textContent = "Couldn't get your location";
      }
    );
  });
}
