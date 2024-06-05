import { cedentials } from "../hyundai/credentials";

const { BlueLinky } = require("bluelinky");

export async function get_status() {
  try {
    const client = new BlueLinky(cedentials);

    // Wait for the client to be ready
    await new Promise((resolve, reject) => {
      client.on("ready", resolve);
      client.on("error", reject);
    });

    const vehicle = client.getVehicle(cedentials.vin);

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
