import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.get("/", (req, res) => {
  res.json(DB.queue);
});

router.post("/checkin", (req, res) => {
  const ticket = {
    id: Date.now(),
    number: "A" + Math.floor(Math.random() * 100),
    status: "waiting",
    ...req.body
  };
  DB.queue.push(ticket);
  res.status(201).json(ticket);
});

export default router;
