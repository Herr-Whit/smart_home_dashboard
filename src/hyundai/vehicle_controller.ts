const BlueLinky = require("bluelinky");

// read credentials from .json file
const;

const client = new BlueLinky();

client.on("ready", async () => {
  const vehicle = client.getVehicle("5NMS55555555555555");
  try {
    const response = await vehicle.lock();
    console.log(response);
  } catch (err) {
    // log the error from the command invocation
  }
});

client.on("error", async (err) => {
  // something went wrong with login
});
