import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.get("/", (req, res) => {
  res.json(DB.appointments);
});

router.post("/", (req, res) => {
  const appt = { id: Date.now(), ...req.body };
  DB.appointments.push(appt);
  res.status(201).json(appt);
});

export default router;
