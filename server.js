import express from "express";
import cors from "cors";

const app = express();
app.use(cors());
app.use(express.json());

// Serve static files from current directory
app.use(express.static('.'));

// Fake DB
const DB = {
  users: [
    { id: 1, phone: "0909123456", password: "123456", role: "admin", name: "Admin" },
    { id: 2, phone: "0909111111", password: "123456", role: "doctor", name: "Dr. A" },
    { id: 3, phone: "0909222222", password: "123456", role: "parent", name: "Nguyễn Văn A" }
  ],
  appointments: [],
  queue: [],
  inventory: [
    { id: 1, name: "6 trong 1", batch: "VX-2026-01", quantity: 120, expiry: "2026-12-30" },
    { id: 2, name: "Viêm gan B", batch: "VX-2025-09", quantity: 15, expiry: "2026-05-15" }
  ],
  staffShifts: []
};

// ===== AUTH =====
// NOTE: use backend_api_python FastAPI for real auth flow (http://localhost:8000/api/auth/login)
// This fake endpoint is kept for legacy demo but may conflict with API client if BASE_URL points to /api on same origin.
// Remove or disable to force full backend check.
// app.post("/api/auth/login", (req, res) => {
//   const { phone, password } = req.body;
//   const user = DB.users.find(u => u.phone === phone && u.password === password);
//   if (!user) return res.status(401).json({ message: "Sai số điện thoại hoặc mật khẩu" });
//   res.json(user);
// });

// ===== APPOINTMENTS =====
app.post("/api/appointments", (req, res) => {
  const appt = { id: Date.now(), ...req.body };
  DB.appointments.push(appt);
  res.json(appt);
});

app.get("/api/appointments", (req, res) => {
  res.json(DB.appointments);
});

// ===== QUEUE =====
app.post("/api/queue/checkin", (req, res) => {
  const ticket = {
    id: Date.now(),
    number: "A" + Math.floor(Math.random() * 100),
    status: "waiting",
    ...req.body
  };
  DB.queue.push(ticket);
  res.json(ticket);
});

app.get("/api/queue", (req, res) => {
  res.json(DB.queue);
});

// ===== INVENTORY =====
app.get("/api/inventory", (req, res) => {
  res.json(DB.inventory);
});

app.post("/api/inventory", (req, res) => {
  const item = { id: Date.now(), ...req.body };
  DB.inventory.push(item);
  res.json(item);
});

// ===== STAFF SHIFTS =====
app.get("/api/staff/shifts", (req, res) => {
  res.json(DB.staffShifts);
});

app.post("/api/staff/shifts", (req, res) => {
  const shift = { id: Date.now(), ...req.body };
  DB.staffShifts.push(shift);
  res.json(shift);
});

// ===== DASHBOARD =====
app.get("/api/dashboard/stats", (req, res) => {
  res.json({
    appointments: DB.appointments.length,
    queue: DB.queue.length,
    inventory: DB.inventory.length,
    staff: DB.staffShifts.length
  });
});

app.listen(3000, () => console.log("SVMS backend running on http://localhost:3000"));
