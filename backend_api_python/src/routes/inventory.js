import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.get("/", (req, res) => {
  res.json(DB.inventory);
});

router.post("/", (req, res) => {
  const item = { id: Date.now(), ...req.body };
  DB.inventory.push(item);
  res.status(201).json(item);
});

export default router;
