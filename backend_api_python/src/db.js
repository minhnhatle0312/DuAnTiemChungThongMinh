export const DB = {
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
