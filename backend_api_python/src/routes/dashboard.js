import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.get("/stats", (req, res) => {
  res.json({
    appointments: DB.appointments.length,
    queue: DB.queue.length,
    inventory: DB.inventory.length,
    staff: DB.staffShifts.length
  });
});

export default router;
