import express from "express";
import cors from "cors";

import authRoutes from "./src/routes/auth.js";
import appointmentRoutes from "./src/routes/appointments.js";
import queueRoutes from "./src/routes/queue.js";
import inventoryRoutes from "./src/routes/inventory.js";
import staffRoutes from "./src/routes/staff.js";
import dashboardRoutes from "./src/routes/dashboard.js";

const app = express();
const PORT = 3000;

app.use(cors());
app.use(express.json());

// Routes
app.use("/api/auth", authRoutes);
app.use("/api/appointments", appointmentRoutes);
app.use("/api/queue", queueRoutes);
app.use("/api/inventory", inventoryRoutes);
app.use("/api/staff", staffRoutes);
app.use("/api/dashboard", dashboardRoutes);

app.listen(PORT, () => {
  console.log(`SVMS backend running at http://localhost:${PORT}`);
});
