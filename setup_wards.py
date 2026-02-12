import os
import django

# 1. Setup Django so this script can access the database
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bbmp_dashboard.settings')
django.setup()

from django.contrib.auth.models import User
from dashboard.models import Profile

# 2. Configuration
common_password = "password123"
print("Starting bulk creation of Ward Engineers...")

# 3. Loop through every ward
for ward_value, ward_label in Profile.WARD_CHOICES:
    if ward_value == 'N/A':
        continue

    # Create username: "Ward 150 - Bellandur" -> "ward150"
    try:
        parts = ward_value.split(' ')
        ward_number = parts[1]

        username = f"ward{ward_number}"
        email = f"ward{ward_number}@bbmp.gov.in"
        first_name = "Engineer"
        last_name = ward_number

        # 4. Create User
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email=email,
                password=common_password
            )
            user.first_name = first_name
            user.last_name = last_name
            user.save()

            # 5. Assign Ward
            # Profile is auto-created by signals, so we just update it
            if hasattr(user, 'profile'):
                user.profile.ward = ward_value
                user.profile.mobile_number = f"99000{ward_number.zfill(5)}"
                user.profile.save()

            print(f"Created: {username} for {ward_label}")
        else:
            print(f"Skipped: {username} (Already exists)")

    except Exception as e:
        print(f"Error with {ward_label}: {e}")

print("------------------------------------------------")
print("SUCCESS! All Ward Engineers have been created.")
# ... (Keep imports at the top) ...

print("Fixing permissions...")

# Find all users that start with 'ward'
ward_users = User.objects.filter(username__startswith='ward')

count = 0
for u in ward_users:
    u.is_staff = True  # <--- This makes them visible as Ward Engineers
    u.save()
    count += 1

print(f"Updated {count} users to be 'Staff'. Refresh your browser now!")