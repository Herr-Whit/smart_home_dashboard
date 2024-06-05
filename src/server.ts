const express = require("express");
const app = express();
import { get_status } from "./hyundai/vehicle_controller";
app.get("/battery_status", (req: any, res: any) => {
  res.send(get_status());
});

app.listen(3000);
