import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.contrib.auth import logout
from django.utils import timezone
from django.db.models import Count, Q
from django.core.serializers.json import DjangoJSONEncoder
from django.urls import reverse_lazy
from django.db.models import Avg, F, DurationField, ExpressionWrapper
from .models import Ticket
from .forms import CustomUserCreationForm, UserRegisterForm, PublicAuthenticationForm, UserEditForm


# --- HELPER FUNCTIONS ---

def is_superuser(user):
    return user.is_superuser


def is_admin_or_staff(user):
    return user.is_staff or user.is_superuser


# --- DASHBOARD & ANALYTICS VIEWS ---

@login_required
@user_passes_test(is_admin_or_staff)
def dashboard_view(request):

    tickets = Ticket.objects.all()

    if request.user.is_staff and not request.user.is_superuser:
        tickets = tickets.filter(assigned_engineer=request.user)

    # --- KPI COUNTS ---
    today = timezone.now().replace(hour=0, minute=0, second=0)

    new_reports_today = tickets.filter(date_reported__gte=today).count()

    resolved_today = tickets.filter(
        status='Resolved',
        date_reported__gte=today
    ).count()

    total_pending = tickets.exclude(status='Resolved').count()

    # --- AVG RESOLUTION TIME ---
    resolved_tickets = tickets.filter(
        status='Resolved',
        resolved_at__isnull=False
    )

    avg_time_days = 0
    if resolved_tickets.exists():
        avg_duration = resolved_tickets.aggregate(
            avg_diff=Avg(F('resolved_at') - F('date_reported'))
        )['avg_diff']

        if avg_duration:
            avg_time_days = round(avg_duration.total_seconds() / 86400, 1)

    # ALWAYS calculate high-priority tickets
    high_priority_tickets = tickets.filter(
        priority='High'
    ).order_by('-date_reported')[:10]

    context = {
        'new_reports_today': new_reports_today,
        'resolved_today': resolved_today,
        'total_pending': total_pending,
        'avg_resolution_time': avg_time_days,
        'recent_tickets': high_priority_tickets,
    }

    return render(request, 'dashboard.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def tickets_view(request):
    """
    Tickets List with Search AND Filters.
    """
    # 1. Start with all tickets
    all_tickets = Ticket.objects.all().order_by('-date_reported')

    # 2. Filter by Engineer (if strictly a Ward Engineer)
    if request.user.is_staff and not request.user.is_superuser:
        all_tickets = all_tickets.filter(assigned_engineer=request.user)

    # --- 3. APPLY FILTERS ---

    # A. Search Query
    search_query = request.GET.get('q', '')
    if search_query:
        if search_query.isdigit():
            all_tickets = all_tickets.filter(id=search_query)
        elif search_query.upper().startswith('BLR-'):
            try:
                t_id = int(search_query.split('-')[1]) - 1000
                all_tickets = all_tickets.filter(id=t_id)
            except:
                pass
        else:
            all_tickets = all_tickets.filter(
                Q(location__icontains=search_query) |
                Q(ward__icontains=search_query) |
                Q(problem__icontains=search_query) |
                Q(description__icontains=search_query)
            )

    # B. Status Filter
    status_filter = request.GET.get('status')
    if status_filter and status_filter != 'All':
        all_tickets = all_tickets.filter(status=status_filter)

    # C. Priority Filter
    priority_filter = request.GET.get('priority')
    if priority_filter and priority_filter != 'All':
        all_tickets = all_tickets.filter(priority=priority_filter)

    # D. Date Filter (Tickets reported ON or AFTER this date)
    date_filter = request.GET.get('date')
    if date_filter:
        all_tickets = all_tickets.filter(date_reported__date__gte=date_filter)

    context = {
        'tickets': all_tickets,
        # Pass values back so they stay in the box after refresh
        'search_query': search_query,
        'current_status': status_filter,
        'current_priority': priority_filter,
        'current_date': date_filter,
    }
    return render(request, 'tickets.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def mapview_view(request):
    """
    Renders the Map View.
    - Superusers see ALL tickets.
    - Ward Engineers see ONLY their assigned tickets.
    """
    # 1. Start with valid GPS tickets
    tickets = Ticket.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    )

    # 2. FILTER for Ward Engineers
    if request.user.is_staff and not request.user.is_superuser:
        tickets = tickets.filter(assigned_engineer=request.user)

    # 3. Select fields needed for the map
    tickets = tickets.values(
        'id', 'problem', 'latitude', 'longitude', 'status', 'location',
        'description', 'ward', 'assigned_engineer__username'
    )

    # 4. Convert to JSON
    tickets_json = json.dumps(list(tickets), cls=DjangoJSONEncoder)

    context = {
        'map_tickets_json': tickets_json,
    }

    return render(request, 'mapview.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def analytics_view(request):
    """
    Displays charts and reports.
    Filtered for Ward Engineers so they don't see city-wide data.
    """
    tickets = Ticket.objects.all()

    # FILTER for Ward Engineers
    if request.user.is_staff and not request.user.is_superuser:
        tickets = tickets.filter(assigned_engineer=request.user)

    # 1. Status Counts
    status_counts = tickets.values('status').annotate(total=Count('status'))

    # 2. Problem Type Counts
    problem_counts = tickets.values('problem').annotate(total=Count('problem'))

    # 3. Recent Activity
    recent_tickets = tickets.order_by('-date_reported')[:5]

    context = {
        'status_data': list(status_counts),
        'problem_data': list(problem_counts),
        'recent_tickets': recent_tickets,
        'total_tickets': tickets.count()
    }
    return render(request, 'analytics.html', context)


# --- USER MANAGEMENT (ADMIN ONLY) ---

@login_required
@user_passes_test(is_admin_or_staff)
def usermanagement_view(request):
    """
    User Management with Search Functionality.
    """
    user_list = User.objects.filter(
        Q(is_staff=True) | Q(is_superuser=True)
    ).distinct().order_by('-is_superuser', 'username')

    # --- SEARCH LOGIC ---
    search_query = request.GET.get('q')
    if search_query:
        user_list = user_list.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(profile__ward__icontains=search_query) # Search by Ward!
        )

    context = {
        'users': user_list,
        'search_query': search_query or ""
    }
    return render(request, 'usermanagement.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def add_user_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('usermanagement')
    else:
        form = CustomUserCreationForm()

    context = {'form': form}
    return render(request, 'add_user.html', context)


@login_required
@user_passes_test(is_superuser)
def toggle_user_active_view(request, user_id):
    user_to_toggle = get_object_or_404(User, id=user_id)
    if not user_to_toggle.is_superuser:
        user_to_toggle.is_active = not user_to_toggle.is_active
        user_to_toggle.save()
    return redirect('usermanagement')


@login_required
@user_passes_test(is_superuser)
def edit_user_view(request, user_id):
    user_to_edit = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user_to_edit)
        if form.is_valid():
            form.save()
            return redirect('usermanagement')
    else:
        form = UserEditForm(instance=user_to_edit)
    context = {'form': form, 'user_to_edit': user_to_edit}
    return render(request, 'edit_user.html', context)


@login_required
@user_passes_test(is_superuser)
def delete_user_view(request, user_id):
    user_to_delete = get_object_or_404(User, id=user_id)
    if user_to_delete == request.user:
        return redirect('usermanagement')

    if request.user.is_superuser and not user_to_delete.is_superuser:
        if request.method == 'POST':
            user_to_delete.delete()
            return redirect('usermanagement')

    return redirect('usermanagement')


# --- AUTHENTICATION VIEWS ---

class CustomLoginView(LoginView):
    template_name = 'login.html'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['username'].widget.attrs.update({'placeholder': 'Username', 'class': 'form-control'})
        form.fields['password'].widget.attrs.update({'placeholder': 'Password', 'class': 'form-control'})
        return form


login_view = CustomLoginView.as_view()


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


# --- PUBLIC FACING VIEWS ---

def public_home_view(request):
    """
    Renders the public homepage.
    POST: Handles ticket submission with Ward saving.
    GET: Fetches map data WITH upvote counts.
    """
    if request.method == 'POST':
        # --- POST Logic (Submission) ---
        problem_type = request.POST.get('category')
        location_desc = request.POST.get('location')
        description = request.POST.get('description')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        photo = request.FILES.get('photo')
        ward_value = None

        assigned_dept = 'General Administration'
        if problem_type in ['Pothole', 'Streetlight', 'Broken Footpath']:
            assigned_dept = 'Engineering Department'
        elif problem_type in ['Garbage', 'Dead Animal']:
            assigned_dept = 'Solid Waste Management (SWM)'
        elif problem_type in ['Drainage', 'Clogged Drain', 'Mosquitoes']:
            assigned_dept = 'Health Department'

        new_ticket = Ticket(
            problem=problem_type,
            location=location_desc,
            description=description,
            status='New',
            priority='Medium',
            department=assigned_dept,
            photo=photo,
            ward=None,
        )

        if latitude and longitude:
            new_ticket.latitude = latitude
            new_ticket.longitude = longitude

        if request.user.is_authenticated and not request.user.is_staff:
            new_ticket.reported_by = request.user

        new_ticket.save()

        friendly_ticket_id = f"BLR-{new_ticket.id + 1000}"
        return redirect('submission_success', friendly_id=friendly_ticket_id)

    else:
        # --- GET Logic (Stats & Map Data) ---

        # 1. Standard Stats
        total_reports = Ticket.objects.count()
        pending_reports = Ticket.objects.filter(status='New').count()
        inprogress_reports = Ticket.objects.filter(status='In Progress').count()
        resolved_reports = Ticket.objects.filter(status='Resolved').count()

        # 2. UPVOTE SYSTEM INTEGRATION
        # We fetch tickets and count the number of upvotes for each
        tickets_queryset = Ticket.objects.exclude(
            Q(status='Resolved') | Q(latitude__isnull=True) | Q(longitude__isnull=True)
        )

        # 3. Create a custom list for the Map JSON
        # This gives the frontend exactly what it needs for the popup buttons
        map_tickets_list = []
        for t in tickets_queryset:
            map_tickets_list.append({
                'id': t.id,
                'problem': t.problem,
                'lat': t.latitude,
                'lng': t.longitude,
                'votes': t.votes_count,  # <--- CHANGED: Use the simple integer field
                'desc': t.description[:50] + "..." if t.description else ""
            })

        context = {
            'total_reports': total_reports,
            'pending_reports': pending_reports,
            'inprogress_reports': inprogress_reports,
            'resolved_reports': resolved_reports,
            'map_tickets_json': json.dumps(map_tickets_list, default=str),  # Send the new list
        }
        return render(request, 'public_home.html', context)

def submission_success_view(request, friendly_id):
    context = {'ticket_id': friendly_id}
    return render(request, 'submission_success.html', context)


def check_status_view(request):
    ticket = None
    error_message = None

    if request.method == 'POST':
        token = request.POST.get('token', '').strip()
        if not token:
            error_message = "Please enter a Token ID."
        else:
            try:
                ticket_id = int(token.split('-')[-1]) - 1000
                ticket = Ticket.objects.get(id=ticket_id)
            except (ValueError, Ticket.DoesNotExist):
                error_message = f"No ticket found with the ID '{token}'."

    context = {'ticket': ticket, 'error_message': error_message}
    return render(request, 'check_status.html', context)


def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('public_login')
    else:
        form = UserRegisterForm()
    context = {'form': form}
    return render(request, 'register.html', context)


class PublicLoginView(LoginView):
    template_name = 'public_login.html'
    authentication_form = PublicAuthenticationForm

    def get_success_url(self):
        return reverse_lazy('public_home')


public_login_view = PublicLoginView.as_view()


@login_required
def public_logout_view(request):
    logout(request)
    return redirect('public_home')


@login_required
def my_profile_view(request):
    user_tickets = Ticket.objects.filter(reported_by=request.user).order_by('-date_reported')
    context = {'user_tickets': user_tickets}
    return render(request, 'my_profile.html', context)


# --- TICKET MANAGEMENT (ADMIN/STAFF) ---

@login_required
@user_passes_test(is_admin_or_staff)
def ticket_detail_view(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        new_priority = request.POST.get('priority')
        if new_status: ticket.status = new_status
        if new_priority: ticket.priority = new_priority
        ticket.save()
        return redirect('ticket_detail', ticket_id=ticket.id)

    context = {'ticket': ticket}
    return render(request, 'ticket_detail.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def delete_ticket_view(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if request.method == 'POST':
        ticket.delete()
        return redirect('dashboard')
    return redirect('ticket_detail', ticket_id=ticket.id)


from django.http import JsonResponse
from django.shortcuts import get_object_or_404


def toggle_upvote_view(request, ticket_id):
    """
    Handles Anonymous Upvoting using Browser Sessions.
    """
    if request.method == 'POST':
        ticket = get_object_or_404(Ticket, id=ticket_id)

        # 1. Get the list of tickets this browser has already voted on
        # We store this in the user's session (cookie)
        voted_tickets = request.session.get('voted_tickets', [])

        if ticket_id in voted_tickets:
            # ALREADY VOTED -> REMOVE VOTE (Toggle Off)
            if ticket.votes_count > 0:
                ticket.votes_count -= 1
            voted_tickets.remove(ticket_id)
            voted = False
        else:
            # NOT VOTED -> ADD VOTE (Toggle On)
            ticket.votes_count += 1
            voted_tickets.append(ticket_id)
            voted = True

        # 2. Save the session and the ticket
        request.session['voted_tickets'] = voted_tickets
        request.session.modified = True
        ticket.save()

        # 3. --- AUTO-ESCALATION LOGIC ---
        # If votes reach 5 (demo threshold), set priority to High
        if ticket.votes_count >= 5 and ticket.priority != 'High':
            ticket.priority = 'High'
            ticket.save()
            print(f"Ticket {ticket.id} Auto-Escalated to HIGH!")

        return JsonResponse({
            'voted': voted,
            'total_upvotes': ticket.votes_count
        })

    return JsonResponse({'error': 'Invalid request'}, status=400)