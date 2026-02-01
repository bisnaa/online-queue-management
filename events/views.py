from django.shortcuts import render, redirect, get_object_or_404
from django.core.files import File
from django.contrib.auth.hashers import make_password, check_password
from io import BytesIO
import qrcode

from .models import Event, Participant, Admin
from .forms import EventForm

# ---------------- Landing ---------------- #
def landing(request):
    return render(request, 'events/landing.html')

# ---------------- Register Event ---------------- #
def register_event(request):
    admin_id = request.session.get('admin_id')
    admin = Admin.objects.get(id=admin_id)

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = admin
            event.save()

            # Generate event link
            event.link = f"http://localhost:8000/events/join/{event.id}/"
            event.save()

            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(event.link)
            qr.make(fit=True)
            img = qr.make_image(fill='black', back_color='white')
            buf = BytesIO()
            img.save(buf)
            filename = f'event_{event.id}_qr.png'
            event.qr_code.save(filename, File(buf), save=True)

            return redirect('event_detail', event_id=event.id)
    else:
        form = EventForm()

    return render(request, 'events/register_event.html', {'form': form})

# ---------------- Edit Event ---------------- #
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            form.save()
            return redirect('admin_dashboard')
    else:
        form = EventForm(instance=event)

    return render(request, 'events/register_event_edit.html', {'form': form, 'event': event})

# ---------------- Event Detail ---------------- #
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    return render(request, 'events/event_detail.html', {'event': event})

# ---------------- Join Event ---------------- #
def join_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    name = request.session.get('user_name', '')
    phone = request.session.get('user_phone', '')

    message = None
    participant = None
    token_limit_reached = False

    if request.method == 'POST':
        name = request.POST.get('name', name).strip()
        phone = request.POST.get('phone', phone).strip()

        if not name or not phone:
            message = "⚠️ Name and phone are required."
        elif not phone.isdigit() or len(phone) != 10:
            message = "⚠️ Phone must be a 10-digit number."
        else:
            participant = Participant.objects.filter(
                event=event, phone=phone, status='waiting'
            ).first()
            if participant:
                message = f"✅ You already have a token: {participant.token}"
            else:
                active_count = event.participants.filter(status='waiting').count()
                if active_count >= event.max_tokens:
                    token_limit_reached = True
                    message = "❌ Token limit reached for this event."
                else:
                    participant = Participant.objects.create(
                        event=event,
                        name=name,
                        phone=phone,
                        token=active_count + 1,
                        status='waiting'
                    )
                    request.session['user_name'] = name
                    request.session['user_phone'] = phone
                    message = f"🎉 Token assigned: {participant.token}"

    current_participant = event.participants.filter(status='waiting').order_by('token').first()

    context = {
        "event": event,
        "message": message,
        "participant": participant,
        "token_limit_reached": token_limit_reached,
        "current_participant": current_participant,
    }
    return render(request, "events/join_event.html", context)

# ---------------- Join Event Choice ---------------- #
def join_event_choice(request):
    message = None
    if request.method == 'POST':
        event_link = request.POST.get('event_link', '').strip()
        try:
            parts = event_link.rstrip('/').split('/')
            event_id = int(parts[-1])
            if not Event.objects.filter(id=event_id).exists():
                raise ValueError("Event does not exist")
            return redirect('join_event', event_id=event_id)
        except Exception:
            message = "Invalid event link. Please check and try again."
    return render(request, 'events/join_event_choice.html', {'message': message})

# ---------------- Cancel Token ---------------- #
def cancel_token(request, participant_id):
    participant = get_object_or_404(Participant, id=participant_id)
    event = participant.event
    participant.delete()

    # Recompute tokens
    waiting_participants = event.participants.filter(status='waiting').order_by('id')
    for idx, p in enumerate(waiting_participants, start=1):
        if p.token != idx:
            p.token = idx
            p.save()

    return redirect('event_detail', event_id=event.id)

# ---------------- Admin Login / Signup ---------------- #
def admin_login(request):
    message = None
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '').strip()
        action = request.POST.get('action')  # signup/login

        if not phone.isdigit() or len(phone) != 10:
            message = 'Phone must be a 10-digit number.'
            return render(request, 'events/admin_login.html', {'message': message, 'name': name, 'phone': phone})

        if action == 'signup':
            if Admin.objects.filter(phone=phone).exists():
                message = 'Admin with this phone already exists. Please login.'
            else:
                hashed = make_password(password)
                admin = Admin.objects.create(name=name, phone=phone, password=hashed)
                request.session['role'] = 'admin'
                request.session['admin_id'] = admin.id
                request.session['user_name'] = admin.name
                request.session['user_phone'] = admin.phone
                return redirect('admin_dashboard')
        else:
            try:
                admin = Admin.objects.get(phone=phone)
                if check_password(password, admin.password):
                    request.session['role'] = 'admin'
                    request.session['admin_id'] = admin.id
                    request.session['user_name'] = admin.name
                    request.session['user_phone'] = admin.phone
                    return redirect('admin_dashboard')
                else:
                    message = 'Incorrect password.'
            except Admin.DoesNotExist:
                message = 'Admin not found. Please sign up.'
    return render(request, 'events/admin_login.html', {'message': message})

# ---------------- Admin Dashboard ---------------- #
def admin_dashboard(request):
    role = request.session.get('role')
    admin_id = request.session.get('admin_id')
    if role != 'admin' or not admin_id:
        return redirect('admin_login')
    events = Event.objects.filter(created_by_id=admin_id).order_by('-date')
    return render(request, 'events/admin_dashboard.html', {'events': events})

# ---------------- Accept Token ---------------- #
def accept_token(request, participant_id):
    participant = get_object_or_404(Participant, id=participant_id)
    if participant.status == 'waiting':
        participant.status = 'accepted'
        participant.save()
    return redirect('event_detail', event_id=participant.event.id)

# ---------------- User Login ---------------- #
def user_login(request):
    message = None
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = ''.join(filter(str.isdigit, request.POST.get('phone', '')))
        if not name:
            message = 'Name cannot be empty.'
        elif len(phone) != 10:
            message = 'Phone must be 10 digits.'
        else:
            request.session['user_name'] = name
            request.session['user_phone'] = phone
            request.session['role'] = 'user'
            return redirect('user_join_choice')
    return render(request, 'events/user_login.html', {'message': message})
