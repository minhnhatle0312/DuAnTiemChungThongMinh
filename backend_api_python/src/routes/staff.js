import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.get("/shifts", (req, res) => {
  res.json(DB.staffShifts);
});

router.post("/shifts", (req, res) => {
  const shift = { id: Date.now(), ...req.body };
  DB.staffShifts.push(shift);
  res.status(201).json(shift);
});

export default router;
