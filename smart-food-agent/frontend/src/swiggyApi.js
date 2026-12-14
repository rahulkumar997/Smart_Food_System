const API_BASE = "http://127.0.0.1:8000/api";

function getUserLocation() {

  return new Promise((resolve, reject) => {

    if (!navigator.geolocation) {
      reject(new Error("Location is not supported"));
      return;
    }

    navigator.geolocation.getCurrentPosition(

      resolve,

      reject,

      {
        enableHighAccuracy: false,
        timeout: 10000,
        maximumAge: 60000
      }

    );

  });

}

export async function searchSwiggyRestaurants(
  query,
  offset = 0
) {

  const position = await getUserLocation();

  const response = await fetch(
    `${API_BASE}/restaurants/search`,
    {

      method: "POST",

      headers: {
        "Content-Type": "application/json"
      },

      body: JSON.stringify({

        query,

        latitude: position.coords.latitude,

        longitude: position.coords.longitude,

        offset

      })

    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Restaurant search failed"
    );
  }

  return data;

}
