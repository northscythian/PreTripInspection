import os
import io
import time  # <-- ДОБАВЛЕНО
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from app import create_app
from app.models import db, Inspection, InspectionStep, Driver, Truck
from app.config import Config
from sqlalchemy import func

# Импорты для PDF
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT

# ===== SETTINGS =====
TOKEN = Config.BOT_TOKEN
ADMIN_CHAT_ID = Config.ADMIN_CHAT_ID

# ===== FLASK INIT =====
app = create_app()
app.app_context().push()

# ===== HELPER: GENERATE UPLOAD PATH WITH PERSONAL_ID + NAME =====
def get_upload_path(driver_id, personal_id, driver_name, inspection_id, file_extension):
    now = datetime.utcnow()
    year = now.strftime('%Y')
    month = now.strftime('%m')
    day = now.strftime('%d')
    safe_name = driver_name.replace(' ', '_') if driver_name else 'unknown'
    folder_name = f"driver_{personal_id}_{safe_name}"
    folder = os.path.join(
        Config.UPLOAD_FOLDER,
        year, month, day,
        folder_name,
        f"inspection_{inspection_id}"
    )
    os.makedirs(folder, exist_ok=True)
    timestamp = now.strftime('%Y%m%d%H%M%S')
    suffix = os.urandom(4).hex()
    filename = f"{timestamp}_{suffix}{file_extension}"
    return os.path.join(folder, filename)

# ===== INSPECTION ITEMS WITH INSTRUCTIONS =====
INSPECTION_ITEMS = [
    {'section': '1. Driver Documents', 'items': [
        ('CDL License', 'Take a clear photo of your valid CDL license.'),
        ('Medical Card', 'Take a clear photo of your valid Medical Examiner\'s Certificate.'),
        ('Logbook / ELD', 'Take a clear photo of your current logbook or ELD record.')
    ]},
    {'section': '2. Emergency Equipment', 'items': [
        ('Fire Extinguisher', 'Take a photo showing the fire extinguisher is secured and pressure gauge is in the green zone.'),
        ('Triangles (3)', 'Take a photo showing three reflective triangles are present and in good condition.'),
        ('Spare Fuses', 'Take a photo showing spare fuses are available.')
    ]},
    {'section': '3. Engine Compartment', 'items': [
        ('Oil Level', 'Take a photo of the dipstick showing proper oil level.'),
        ('Coolant Level', 'Take a photo of the coolant reservoir showing proper level.'),
        ('Belts & Hoses', 'Take a photo showing belts and hoses are intact without cracks or leaks.'),
        ('Leaks (Oil/Fluid)', 'Take a photo showing no leaks under the engine compartment.')
    ]},
    {'section': '4. Front of Tractor', 'items': [
        ('Hood / Grille', 'Take a photo of the hood and grille for any damage.'),
        ('Headlights (High/Low)', 'Take a photo showing headlights are working (high and low beams).'),
        ('Turn Signals', 'Take a photo showing front turn signals are working.'),
        ('Windshield (Cracks/Chips)', 'Take a photo of the windshield for any cracks or chips.')
    ]},
    {'section': '5. Driver Side', 'items': [
        ('Left Steer Tire (Tread/Pressure/Damage)', 'Take a photo of the left steer tire showing tread depth and any damage, then enter the pressure in psi.'),
        ('Left Steer Rim', 'Take a photo of the left steer rim for any cracks or damage.'),
        ('Left Mirror', 'Take a photo showing the left mirror is secure and not broken.'),
        ('Suspension (Leaf/Pneumatic)', 'Take a photo of the left suspension showing no broken springs or air leaks.'),
        ('Brake Hose', 'Take a photo of the left brake hose for any cuts or leaks.')
    ]},
    {'section': '6. Passenger Side', 'items': [
        ('Right Steer Tire (Tread/Pressure/Damage)', 'Take a photo of the right steer tire showing tread depth and any damage, then enter the pressure in psi.'),
        ('Right Steer Rim', 'Take a photo of the right steer rim for any cracks or damage.'),
        ('Right Mirror', 'Take a photo showing the right mirror is secure and not broken.'),
        ('Suspension (Leaf/Pneumatic)', 'Take a photo of the right suspension showing no broken springs or air leaks.'),
        ('Brake Hose', 'Take a photo of the right brake hose for any cuts or leaks.')
    ]},
    {'section': '7. Rear of Tractor', 'items': [
        ('Brake Lights', 'Take a photo showing brake lights are working.'),
        ('Turn Signals', 'Take a photo showing rear turn signals are working.'),
        ('Mud Flaps', 'Take a photo showing mud flaps are intact and secure.')
    ]},
    {'section': '8. Coupling System', 'items': [
        ('Fifth Wheel (Lubricated)', 'Take a photo showing the fifth wheel is properly lubricated.'),
        ('Kingpin (Locked)', 'Take a photo showing the kingpin is locked.'),
        ('Air Lines (Glad Hands)', 'Take a photo of the glad hands connections and air lines.'),
        ('Electrical Cable', 'Take a photo showing the electrical cable is connected and intact.')
    ]},
    {'section': '9. Trailer Front', 'items': [
        ('Landing Gear (Raised)', 'Take a photo showing the landing gear is fully raised.'),
        ('ABS Light', 'Take a photo showing the ABS light is off or working properly.')
    ]},
    {'section': '10. Trailer Driver Side', 'items': [
        ('Drive Tires (1-3) (Tread/Pressure/Damage)', 'Take a photo of drive tires 1-3 showing tread depth and any damage, then enter the pressure in psi.'),
        ('Rims', 'Take a photo of the rims for any cracks or damage.'),
        ('Marker Lights', 'Take a photo showing marker lights are working.'),
        ('DOT Tape', 'Take a photo showing DOT tape is present and reflective.')
    ]},
    {'section': '11. Trailer Rear', 'items': [
        ('Brake Lights', 'Take a photo showing trailer brake lights are working.'),
        ('Turn Signals', 'Take a photo showing trailer turn signals are working.'),
        ('Doors / Latches', 'Take a photo showing doors and latches are secure.'),
        ('Cargo Securement', 'Take a photo showing cargo is properly secured.')
    ]},
    {'section': '12. Trailer Passenger Side', 'items': [
        ('Drive Tires (4-6) (Tread/Pressure/Damage)', 'Take a photo of drive tires 4-6 showing tread depth and any damage, then enter the pressure in psi.'),
        ('Rims', 'Take a photo of the rims for any cracks or damage.'),
        ('Marker Lights', 'Take a photo showing marker lights are working.')
    ]},
    {'section': '13. In-Cab Inspection', 'items': [
        ('Seat Belts', 'Take a photo showing seat belts are present and working.'),
        ('Horn (Air/Electric)', 'Take a photo showing horn is working.'),
        ('Wipers / Washers', 'Take a photo showing wipers and washers are working.'),
        ('Gauges (Oil/Temp)', 'Take a photo of the gauges showing normal readings.'),
        ('No Warning Lights', 'Take a photo showing no warning lights on the dashboard.'),
        ('Steering Play (Excessive > 10 deg)', 'Take a photo or describe the steering play.')
    ]},
    {'section': '14. Air Brake Test', 'items': [
        ('Air Brake Test (Full Procedure)', 'Record a video of the complete air brake test procedure as per FMCSA guidelines.')
    ]},
    {'section': '15. Road Test', 'items': [
        ('Smooth Acceleration', 'Check smooth acceleration – was it successful?'),
        ('Straight-Line Braking', 'Check straight-line braking – was it successful?'),
        ('No Pulling to Side', 'Check if the vehicle pulls to one side – was it successful?')
    ]}
]

# Flatten items with index, section, item, instruction
FLAT_ITEMS = []
for sec in INSPECTION_ITEMS:
    for item, instruction in sec['items']:
        FLAT_ITEMS.append({
            'index': len(FLAT_ITEMS),
            'section': sec['section'],
            'item': item,
            'instruction': instruction
        })

def get_tire_limits(item_name):
    if 'steer' in item_name.lower():
        return (100, 120)
    elif 'drive' in item_name.lower():
        return (80, 100)
    return None

# ===== HELPER: SEND MESSAGE =====
async def send_message(context, chat_id, text, reply_markup=None, parse_mode=None):
    await context.bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=parse_mode)

# ===== PDF GENERATOR =====
def generate_pdf_report(inspection, steps, driver_name, truck_plate):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=72)
    
    styles = getSampleStyleSheet()
    title_style = styles['Title']
    cell_style = ParagraphStyle(
        'CellStyle',
        parent=styles['Normal'],
        fontSize=9,
        leading=10,
        alignment=TA_LEFT,
        spaceBefore=2,
        spaceAfter=2
    )
    
    story = []
    story.append(Paragraph(f"Inspection Report #{inspection.id}", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    pending_count = sum(1 for s in steps if s.status == 'Pending')
    
    info_data = [
        ['Driver:', driver_name],
        ['Truck:', truck_plate],
        ['Date:', inspection.date.strftime('%Y-%m-%d %H:%M') if inspection.date else datetime.utcnow().strftime('%Y-%m-%d %H:%M')],
        ['Status:', inspection.final_status],
        ['Defects:', str(inspection.defects)],
        ['Pending:', str(pending_count)]
    ]
    
    info_table = Table(info_data, colWidths=[1.5*inch, 3*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('BACKGROUND', (0,0), (0,-1), colors.lightgrey),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.3*inch))
    
    table_data = [['#', 'Item', 'Status', 'File']]
    for idx, step in enumerate(steps, 1):
        status = step.status or 'N/A'
        if step.pressure:
            status += f" ({step.pressure} psi)"
        filename = os.path.basename(step.photo_path) if step.photo_path else ''
        table_data.append([
            Paragraph(str(idx), cell_style),
            Paragraph(step.item_name, cell_style),
            Paragraph(status, cell_style),
            Paragraph(filename, cell_style)
        ])
    
    col_widths = [0.5*inch, 3*inch, 1.2*inch, 1.5*inch]
    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 9),
        ('BACKGROUND', (2,1), (2,-1), colors.lightgrey),
    ]))
    story.append(table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer

# ===== HANDLERS =====

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    context.user_data.clear()
    await send_message(context, chat_id, "🚛 Please enter your unique Driver ID (e.g., 001):")
    context.user_data['state'] = 'awaiting_driver_id'

async def repeat_current_step(chat_id, context):
    step_idx = context.user_data.get('step_index')
    if step_idx is None or step_idx >= len(FLAT_ITEMS):
        await finish_inspection(chat_id, context)
        return
    item = FLAT_ITEMS[step_idx]
    context.user_data['current_item'] = item
    section = item['section']
    item_name = item['item']
    instruction = item['instruction']
    is_tire = 'tire' in item_name.lower()
    is_doc = any(x in item_name.lower() for x in ['cdl', 'medical', 'logbook'])

    if 'road test' in section.lower():
        keyboard = [[
            InlineKeyboardButton("✅ Yes", callback_data=f"road_yes_{step_idx}"),
            InlineKeyboardButton("❌ No", callback_data=f"road_no_{step_idx}")
        ]]
        await send_message(context, chat_id,
            f"🚦 {section} – {item_name}\n{instruction}\nWas the test passed successfully?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data['state'] = 'awaiting_road_answer'
    elif 'air brake test' in section.lower():
        await send_message(context, chat_id, f"🎥 {section} – {item_name}\n{instruction}\nPlease send a video of the test.")
        context.user_data['state'] = 'awaiting_video'
    elif is_doc:
        await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}")
        context.user_data['state'] = 'awaiting_photo_doc'
    elif is_tire:
        await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}\nPlease send the photo first, then enter the tire pressure in psi.")
        context.user_data['state'] = 'awaiting_photo_tire'
    else:
        await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}")
        context.user_data['state'] = 'awaiting_photo_general'

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    state = context.user_data.get('state')
    text = update.message.text.strip()

    if state == 'awaiting_driver_id':
        driver = Driver.query.filter_by(personal_id=text).first()
        if not driver:
            await send_message(context, chat_id, "❌ Driver not found. Please try again.")
            return

        context.user_data['driver_id'] = driver.id
        context.user_data['driver_personal_id'] = driver.personal_id
        context.user_data['driver_name'] = driver.name
        await send_message(context, chat_id, f"✅ Hello, {driver.name}!\nPlease enter the truck number:")
        context.user_data['state'] = 'awaiting_truck'

    elif state == 'awaiting_truck':
        truck = Truck.query.filter_by(plate=text).first()
        if not truck:
            truck = Truck(
                plate=text,
                brand="Unknown",
                model="Unknown",
                current_odometer=0
            )
            db.session.add(truck)
            db.session.commit()
            await send_message(context, chat_id, f"🆕 New truck created: {text}")
        else:
            await send_message(context, chat_id, f"✅ Truck {truck.plate} found.")

        context.user_data['truck_id'] = truck.id
        context.user_data['step_index'] = 0

        inspection = Inspection(
            driver_id=context.user_data['driver_id'],
            truck_id=truck.id,
            inspector="Telegram Bot",
            final_status="IN_PROGRESS"
        )
        db.session.add(inspection)
        db.session.commit()
        context.user_data['inspection_id'] = inspection.id

        await send_message(context, chat_id, f"✅ Truck {truck.plate} selected. Starting inspection.")
        await ask_next_step(chat_id, context)

    elif state == 'awaiting_pressure':
        try:
            pressure = float(text.replace(',', '.'))
            item_name = context.user_data['current_item']['item']
            limits = get_tire_limits(item_name)
            if limits:
                min_p, max_p = limits
                status = 'OK' if min_p <= pressure <= max_p else 'Defect'
            else:
                status = 'Defect'
            step = InspectionStep(
                inspection_id=context.user_data['inspection_id'],
                step_number=context.user_data['step_index'],
                item_name=item_name,
                status=status,
                photo_path=context.user_data.get('last_photo_path'),
                pressure=pressure
            )
            db.session.add(step)
            db.session.commit()
            context.user_data['step_index'] += 1
            await ask_next_step(chat_id, context)
        except ValueError:
            await send_message(context, chat_id, "❌ Please enter a valid number, e.g., 110.")

    else:
        await send_message(context, chat_id, "Unknown command or state. Use /cancel to cancel.")
        if 'step_index' in context.user_data:
            await repeat_current_step(chat_id, context)
        else:
            await send_message(context, chat_id, "Start with /start")

async def ask_next_step(chat_id, context):
    step_idx = context.user_data.get('step_index', 0)
    if step_idx >= len(FLAT_ITEMS):
        await finish_inspection(chat_id, context)
        return

    item = FLAT_ITEMS[step_idx]
    context.user_data['current_item'] = item
    section = item['section']
    item_name = item['item']
    instruction = item['instruction']
    is_tire = 'tire' in item_name.lower()
    is_doc = any(x in item_name.lower() for x in ['cdl', 'medical', 'logbook'])

    if 'road test' in section.lower():
        keyboard = [[
            InlineKeyboardButton("✅ Yes", callback_data=f"road_yes_{step_idx}"),
            InlineKeyboardButton("❌ No", callback_data=f"road_no_{step_idx}")
        ]]
        await send_message(context, chat_id,
            f"🚦 {section} – {item_name}\n{instruction}\nWas the test passed successfully?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data['state'] = 'awaiting_road_answer'
        return

    if 'air brake test' in section.lower():
        await send_message(context, chat_id, f"🎥 {section} – {item_name}\n{instruction}\nPlease send a video of the test.")
        context.user_data['state'] = 'awaiting_video'
        return

    if is_doc:
        await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}")
        context.user_data['state'] = 'awaiting_photo_doc'
        return

    if is_tire:
        await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}\nPlease send the photo first, then enter the tire pressure in psi.")
        context.user_data['state'] = 'awaiting_photo_tire'
        return

    await send_message(context, chat_id, f"📸 {section} – {item_name}\n{instruction}")
    context.user_data['state'] = 'awaiting_photo_general'

# ===== ROAD TEST CALLBACK =====
async def road_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    data = query.data
    _, answer, step_idx = data.split('_')
    step_idx = int(step_idx)
    current_step = context.user_data.get('step_index')
    if step_idx != current_step:
        await query.edit_message_text("❌ This is not the current step. Please proceed in order.")
        return

    item = context.user_data['current_item']
    status = 'OK' if answer == 'yes' else 'Defect'
    step = InspectionStep(
        inspection_id=context.user_data['inspection_id'],
        step_number=step_idx,
        item_name=item['item'],
        status=status,
        photo_path=None
    )
    db.session.add(step)
    db.session.commit()
    context.user_data['step_index'] += 1
    await query.edit_message_text(f"✅ {item['item']} – {'Passed' if answer == 'yes' else 'Failed'}")
    await ask_next_step(chat_id, context)

# ===== PHOTO HANDLER =====
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    state = context.user_data.get('state')

    if state == 'awaiting_video':
        await send_message(context, chat_id, "❌ This step requires a video (MP4). Please send a video file.")
        return

    if state not in ['awaiting_photo_doc', 'awaiting_photo_general', 'awaiting_photo_tire']:
        await send_message(context, chat_id, "❌ Unknown state. If you are lost, use /cancel to restart.")
        return

    photo_file = await update.message.photo[-1].get_file()
    driver_id = context.user_data['driver_id']
    personal_id = context.user_data['driver_personal_id']
    driver_name = context.user_data['driver_name']
    inspection_id = context.user_data['inspection_id']
    filepath = get_upload_path(driver_id, personal_id, driver_name, inspection_id, '.jpg')
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    await photo_file.download_to_drive(filepath)
    relative_path = os.path.relpath(filepath, Config.UPLOAD_FOLDER)
    context.user_data['last_photo_path'] = relative_path

    step_idx = context.user_data.get('step_index')
    item = context.user_data['current_item']

    if state == 'awaiting_photo_doc':
        status = 'Pending'
        step = InspectionStep(
            inspection_id=context.user_data['inspection_id'],
            step_number=step_idx,
            item_name=item['item'],
            status=status,
            photo_path=relative_path
        )
        db.session.add(step)
        db.session.commit()
        context.user_data['step_index'] += 1
        await ask_next_step(chat_id, context)

    elif state == 'awaiting_photo_general':
        status = 'OK'
        step = InspectionStep(
            inspection_id=context.user_data['inspection_id'],
            step_number=step_idx,
            item_name=item['item'],
            status=status,
            photo_path=relative_path
        )
        db.session.add(step)
        db.session.commit()
        context.user_data['step_index'] += 1
        await ask_next_step(chat_id, context)

    elif state == 'awaiting_photo_tire':
        context.user_data['last_photo_path'] = relative_path
        await send_message(context, chat_id, "Please enter the tire pressure in psi:")
        context.user_data['state'] = 'awaiting_pressure'

# ===== VIDEO HANDLER =====
async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    state = context.user_data.get('state')

    if state in ['awaiting_photo_doc', 'awaiting_photo_general', 'awaiting_photo_tire']:
        await send_message(context, chat_id, "❌ This step requires a photo. Please send a photo.")
        return

    if state != 'awaiting_video':
        await send_message(context, chat_id, "❌ Video is not required for this step. Please follow the instructions.")
        await repeat_current_step(chat_id, context)
        return

    video = update.message.video
    if not video:
        await send_message(context, chat_id, "Please send a video file (MP4).")
        return

    driver_id = context.user_data['driver_id']
    personal_id = context.user_data['driver_personal_id']
    driver_name = context.user_data['driver_name']
    inspection_id = context.user_data['inspection_id']
    filepath = get_upload_path(driver_id, personal_id, driver_name, inspection_id, '.mp4')
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    file = await video.get_file()
    await file.download_to_drive(filepath)
    relative_path = os.path.relpath(filepath, Config.UPLOAD_FOLDER)

    step_idx = context.user_data.get('step_index')
    item = context.user_data['current_item']
    step = InspectionStep(
        inspection_id=context.user_data['inspection_id'],
        step_number=step_idx,
        item_name=item['item'],
        status='Pending',
        photo_path=relative_path
    )
    db.session.add(step)
    db.session.commit()
    context.user_data['step_index'] += 1
    await send_message(context, chat_id, "✅ Video received. Moving to next step.")
    await ask_next_step(chat_id, context)

# ===== FINISH INSPECTION =====
async def finish_inspection(chat_id, context):
    inspection = Inspection.query.get(context.user_data['inspection_id'])
    steps = InspectionStep.query.filter_by(inspection_id=inspection.id).all()
    defects = sum(1 for s in steps if s.status == 'Defect')
    pending = sum(1 for s in steps if s.status == 'Pending')
    inspection.total_items = len(steps)
    inspection.defects = defects
    inspection.critical_defects = 0
    inspection.score = round(((len(steps) - defects - pending) / len(steps)) * 100) if steps else 100
    inspection.final_status = 'PASS' if (defects == 0 and pending == 0) else 'REVIEW' if defects < 3 else 'FAIL'
    db.session.commit()

    driver_name = context.user_data.get('driver_name', 'Unknown')
    truck_plate = inspection.truck.plate

    # --- ЛОКАЛЬНОЕ СОХРАНЕНИЕ PDF ---
    if steps and steps[0].photo_path:
        first_photo_path = os.path.join(Config.UPLOAD_FOLDER, steps[0].photo_path)
        inspection_folder = os.path.dirname(first_photo_path)
    else:
        now = datetime.utcnow()
        year = now.strftime('%Y')
        month = now.strftime('%m')
        day = now.strftime('%d')
        safe_name = driver_name.replace(' ', '_')
        inspection_folder = os.path.join(
            Config.UPLOAD_FOLDER,
            year, month, day,
            f"driver_{context.user_data['driver_personal_id']}_{safe_name}",
            f"inspection_{inspection.id}"
        )
        os.makedirs(inspection_folder, exist_ok=True)

    pdf_buffer = generate_pdf_report(inspection, steps, driver_name, truck_plate)
    pdf_path = os.path.join(inspection_folder, f"report_{inspection.id}.pdf")
    with open(pdf_path, 'wb') as f:
        f.write(pdf_buffer.getvalue())
    print(f"✅ PDF saved locally: {pdf_path}")

    # Сообщение водителю
    await send_message(context, chat_id,
        f"✅ Inspection completed!\n"
        f"Truck: {truck_plate}\n"
        f"Status: {inspection.final_status}\n"
        f"Defects: {defects}\n"
        f"Pending review: {pending}\n\n"
        f"📄 PDF report saved locally at:\n{pdf_path}\n\n"
        f"Use /start to begin a new inspection."
    )

    # Отправка PDF и уведомления администратору
    if ADMIN_CHAT_ID:
        pdf_buffer.seek(0)
        await context.bot.send_document(
            chat_id=ADMIN_CHAT_ID,
            document=pdf_buffer,
            filename=f"inspection_{inspection.id}_{driver_name}.pdf",
            caption=f"📋 Inspection #{inspection.id} completed by {driver_name} (Truck: {truck_plate})"
        )
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=(
                f"📋 **Inspection #{inspection.id}**\n"
                f"Driver: {driver_name}\n"
                f"Truck: {truck_plate}\n"
                f"Status: {inspection.final_status}\n"
                f"Defects: {defects}\n"
                f"Pending: {pending}\n"
                f"PDF saved locally: {pdf_path}"
            ),
            parse_mode='Markdown'
        )

    # Очистка состояния
    context.user_data.clear()

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await send_message(context, chat_id, "❌ Operation cancelled.")
    context.user_data.clear()

# ===== MAIN (исправленная) =====
def main():
    while True:
        try:
            application = Application.builder().token(TOKEN).build()

            application.add_handler(CommandHandler("start", start))
            application.add_handler(CommandHandler("cancel", cancel))
            application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
            application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
            application.add_handler(MessageHandler(filters.VIDEO, handle_video))
            application.add_handler(CallbackQueryHandler(road_callback, pattern="^road_"))

            print("🤖 Bot started and listening...")
            application.run_polling(poll_interval=1.0, timeout=60)
        except Exception as e:
            print(f"❌ Bot crashed with error: {e}")
            print("🔄 Restarting in 10 seconds...")
            time.sleep(10)

if __name__ == '__main__':
    main()