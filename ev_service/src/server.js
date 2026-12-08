const express = require("express");
const app = express();

const { BlueLinky } = require("bluelinky");
const credentials = require('./credentials');

async function get_status() {
  try {
    const client = new BlueLinky(credentials);

    // Wait for the client to be ready
    await new Promise((resolve, reject) => {
      client.on("ready", resolve);
      client.on("error", reject);
    });

    const vehicle = client.getVehicle(credentials.vin);

    try {
      const response = await vehicle.status();
      console.log(response);
      return response;
    } catch (err) {
      console.error("Error fetching vehicle status:", err);
    }
  } catch (err) {
    console.error("Error initializing BlueLinky client:", err);
  }
}

app.get("/car_state", async (req, res) => {
  const status = await get_status();
  status_json = JSON.stringify(status);
  res.send(status_json);
});

app.listen(3000);
