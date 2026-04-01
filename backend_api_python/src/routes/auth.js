import express from "express";
import { DB } from "../db.js";

const router = express.Router();

router.post("/login", (req, res) => {
  const { phone, password } = req.body;
  const user = DB.users.find(u => u.phone === phone && u.password === password);
  if (!user) return res.status(401).json({ message: "Sai số điện thoại hoặc mật khẩu" });
  res.json(user);
});

router.post("/register", (req, res) => {
  const { phone, password, role, name } = req.body;
  const exists = DB.users.find(u => u.phone === phone);
  if (exists) return res.status(400).json({ message: "Số điện thoại đã tồn tại" });

  const user = { id: Date.now(), phone, password, role, name };
  DB.users.push(user);
  res.status(201).json(user);
});

export default router;
