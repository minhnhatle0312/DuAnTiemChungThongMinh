from pathlib import Path
path = Path(r'd:\Dự án tiêm chủng thông minh\backend_api_python\modules\queue_routes.py')
text = path.read_text(encoding='utf-8')
old = '''        entry_dict["appointment_date"] = (
            entry.appointment.appointment_date.isoformat()
            if entry.appointment
            else None
        )'''
new = '''        entry_dict["appointment_date"] = (
            entry.appointment.scheduled_at.isoformat()
            if entry.appointment and entry.appointment.scheduled_at
            else None
        )'''
text = text.replace(old, new)
path.write_text(text, encoding='utf-8')
print('patched')
